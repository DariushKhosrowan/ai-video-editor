/* Khordegir Studio — timeline edits (trim, split, ripple delete, cut a range, crop) + undo/redo. Pure functions.
 *
 * JS twin of khordegir/timeline_edits.py: same schema, same functions, same rounding (milliseconds, halves up), so the
 * Timeline's preview and Finish's export agree to the millisecond. tests/test_timeline_edits.py runs the shared cases in
 * tests/fixtures/timeline_edits_cases.json through both; lib/timelineEdits.test.js tests this file and the History.
 *
 * session.edits = { v: 1, clips: [{ part, in, out }], known: [part names], crop: { x, y, w, h, aspect? } | null }
 * A clip is a piece of one part (seconds on that part's clock); the program is the clips back to back (no gaps), so a
 * delete closes the gap and a trim shifts what follows. Crop: one rectangle on the 1920×1080 finish frame.
 * No `edits` key = no edits (every session made before this): old sessions open and finish unchanged.
 * Contract + migration: docs/timeline-editing.md.
 */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module && module.exports) module.exports = api;
  if (root) root.KhTimelineEdits = api; // the Studio page (and Node, where the repo's package.json makes this an ES module)
})(typeof globalThis !== "undefined" ? globalThis : typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const SCHEMA_VERSION = 1, FRAME_W = 1920, FRAME_H = 1080, MIN_CLIP = 0.04, PART_MIN = 0.02, MIN_CROP = 64;
  const ASPECTS = { "16:9": [16, 9], "9:16": [9, 16], "1:1": [1, 1], "4:5": [4, 5], "4:3": [4, 3] };

  const r3 = (x) => Math.floor(Number(x) * 1000 + 0.5) / 1000 + 0;
  const ri = (x) => Math.floor(Number(x) + 0.5);
  function num(v, d = null) {
    if (v === null || v === undefined || v === "" || typeof v === "boolean") return d;
    const f = Number(v);
    return Number.isFinite(f) ? f : d;
  }
  const clone = (o) => JSON.parse(JSON.stringify(o));

  // ---------------------------------------------------------------- parts
  function partsOf(session) {
    const out = [];
    for (const seg of (session && session.segments) || []) {
      if (!seg || typeof seg !== "object" || !seg.name) continue;
      const keep = num(seg.keep), dur = num(seg.duration);
      const len = keep !== null ? keep : dur;
      if (len !== null && len <= PART_MIN) continue;
      out.push({ name: String(seg.name), len: len === null ? null : r3(len) });
    }
    return out;
  }
  const defaultClips = (parts) => parts.map((p) => ({ part: p.name, in: 0, out: p.len }));
  const empty = (parts) => ({ v: SCHEMA_VERSION, clips: defaultClips(parts), known: parts.map((p) => p.name), crop: null });

  // ---------------------------------------------------------------- crop
  function clampCrop(crop) {
    if (!crop || typeof crop !== "object") return null;
    let x = num(crop.x), y = num(crop.y), w = num(crop.w), h = num(crop.h);
    if (x === null || y === null || w === null || h === null) return null;
    w = Math.max(MIN_CROP, Math.min(FRAME_W, ri(w))); h = Math.max(MIN_CROP, Math.min(FRAME_H, ri(h)));
    w -= w % 2; h -= h % 2;
    x = Math.max(0, Math.min(FRAME_W - w, ri(x))); y = Math.max(0, Math.min(FRAME_H - h, ri(y)));
    x -= x % 2; y -= y % 2;
    if (w >= FRAME_W && h >= FRAME_H) return null;
    const out = { x, y, w, h };
    if (typeof crop.aspect === "string" && ASPECTS[crop.aspect]) out.aspect = crop.aspect;
    return out;
  }
  function cropPreset(aspect, cx = 0.5, cy = 0.5) {
    if (!ASPECTS[aspect]) throw new Error(`unknown aspect ${aspect}`);
    const [aw, ah] = ASPECTS[aspect];
    let w, h;
    if (FRAME_W * ah <= FRAME_H * aw) { w = FRAME_W; h = (FRAME_W * ah) / aw; } else { w = (FRAME_H * aw) / ah; h = FRAME_H; }
    w = Math.trunc(w); h = Math.trunc(h); w -= w % 2; h -= h % 2;
    return clampCrop({ x: cx * FRAME_W - w / 2, y: cy * FRAME_H - h / 2, w, h, aspect });
  }

  // ---------------------------------------------------------------- normalise / migrate
  function normalize(edits, parts) {
    if (!edits || typeof edits !== "object" || Array.isArray(edits)) return null;
    const lens = new Map(parts.map((p) => [p.name, p.len]));
    const raw = Array.isArray(edits.clips) ? edits.clips : defaultClips(parts);
    const clips = [];
    for (const c of raw) {
      if (!c || typeof c !== "object" || !lens.has(String(c.part || ""))) continue;
      const name = String(c.part), ln = lens.get(name);
      const a = Math.max(0, num(c.in, 0) || 0);
      let b = num(c.out);
      if (b === null) b = ln; else if (ln !== null) b = Math.min(b, ln);
      if (ln !== null && a >= ln) continue;
      if (b !== null && b - a < MIN_CLIP - 1e-9) continue;
      clips.push({ part: name, in: r3(a), out: b === null ? null : r3(b) });
    }
    const known = new Set([...(Array.isArray(edits.known) ? edits.known.filter((k) => typeof k === "string") : []),
      ...raw.filter((c) => c && typeof c === "object" && c.part).map((c) => String(c.part))]);
    for (const p of parts) if (!known.has(p.name)) clips.push({ part: p.name, in: 0, out: p.len });
    return { v: SCHEMA_VERSION, clips, known: parts.map((p) => p.name), crop: clampCrop(edits.crop) };
  }
  function migrate(session) {
    const s = clone(session || {});
    if (s.edits === undefined || s.edits === null) { delete s.edits; return s; }
    const v = Math.trunc(num(s.edits && typeof s.edits === "object" ? s.edits.v : null, 1) || 1);
    if (v > SCHEMA_VERSION) throw new Error(`the session's timeline edits are schema v${v}; this Studio reads up to v${SCHEMA_VERSION} — update the Studio`);
    const n = normalize(s.edits, partsOf(s));
    if (n === null) delete s.edits; else s.edits = n;
    return s;
  }
  function isIdentity(edits, parts) {
    if (!edits) return true;
    if (edits.crop) return false;
    const want = defaultClips(parts), got = edits.clips || [];
    if (got.length !== want.length) return false;
    for (let k = 0; k < got.length; k += 1) {
      const g = got[k], w = want[k];
      if (g.part !== w.part || Math.abs(g.in) > 1e-3) return false;
      if ((g.out === null) !== (w.out === null) || (g.out !== null && Math.abs(g.out - w.out) > 1e-3)) return false;
    }
    return true;
  }
  function sessionEdits(session) {
    const parts = partsOf(session), e = migrate(session).edits;
    return isIdentity(e, parts) ? null : e;
  }

  // ---------------------------------------------------------------- the program
  const clipLen = (c) => Math.max(0, (c.out !== null && c.out !== undefined ? c.out : c.in) - c.in);
  function program(edits) {
    let off = 0;
    return ((edits && edits.clips) || []).map((c, i) => { const len = clipLen(c); const o = Object.assign({}, c, { i, off: r3(off), len: r3(len) }); off += len; return o; });
  }
  const total = (edits) => r3(((edits && edits.clips) || []).reduce((s, c) => s + clipLen(c), 0));
  function locate(edits, t) {
    const pr = program(edits);
    if (!pr.length) return null;
    t = Math.max(0, Number(t));
    for (const c of pr) {
      if (t < c.off + c.len - 1e-9 || c === pr[pr.length - 1]) {
        const dt = Math.min(Math.max(0, t - c.off), c.len);
        return { i: c.i, part: c.part, src: r3(c.in + dt) };
      }
    }
    return null;
  }
  function toProgram(edits, part, src) {
    for (const c of program(edits)) if (c.part === part && c.in - 1e-6 <= src && src <= c.in + c.len + 1e-6) return r3(c.off + (src - c.in));
    return null;
  }
  // like toProgram, but a moment that was cut out maps to where it would have been (the start of the next kept clip,
  // or the end): flags inside a removed range still sort and show in order
  function toProgramNearest(edits, parts, part, src) {
    const t = toProgram(edits, part, src);
    if (t !== null) return t;
    const order = new Map(parts.map((p, k) => [p.name, k])), pi = order.has(part) ? order.get(part) : Infinity;
    for (const c of program(edits)) { const ci = order.get(c.part); if (ci > pi || (ci === pi && c.in >= src)) return c.off; }
    return total(edits);
  }
  function withClips(edits, clips) {
    const e = clone(edits || {});
    e.clips = clips.filter((c) => clipLen(c) >= MIN_CLIP - 1e-9).map((c) => ({ part: c.part, in: r3(c.in), out: c.out === null || c.out === undefined ? null : r3(c.out) }));
    e.v = SCHEMA_VERSION;
    return e;
  }

  // ---------------------------------------------------------------- edit operations (pure)
  function split(edits, t) {
    const clips = clone(edits.clips || []);
    for (const c of program(edits)) {
      if (c.off + MIN_CLIP <= t && t <= c.off + c.len - MIN_CLIP) {
        const at = r3(c.in + (t - c.off)), i = c.i;
        clips.splice(i, 1, Object.assign({}, clips[i], { out: at }), Object.assign({}, clips[i], { in: at }));
        break;
      }
    }
    return withClips(edits, clips);
  }
  function deleteClip(edits, i) {
    const clips = clone(edits.clips || []);
    if (i >= 0 && i < clips.length) clips.splice(i, 1);
    return withClips(edits, clips);
  }
  function cutRange(edits, a, b) {
    a = Math.max(0, Number(a)); b = Math.max(0, Number(b));
    if (a > b) [a, b] = [b, a];
    if (b - a < 1e-6) return withClips(edits, edits.clips || []);
    const out = [];
    for (const c of program(edits)) {
      const s = c.off, e = c.off + c.len, base = { part: c.part, in: c.in, out: c.out };
      if (e <= a + 1e-9 || s >= b - 1e-9) { out.push(base); continue; }
      if (s < a) out.push(Object.assign({}, base, { out: c.in + (a - s) }));
      if (e > b) out.push(Object.assign({}, base, { in: c.in + (b - s) }));
    }
    return withClips(edits, out);
  }
  function trim(edits, i, edge, src, partLen = null) {
    const clips = clone(edits.clips || []);
    if (!(i >= 0 && i < clips.length)) return withClips(edits, clips);
    const c = clips[i];
    src = Number(src);
    if (edge === "in") {
      const hi = (c.out !== null && c.out !== undefined ? c.out : src + MIN_CLIP) - MIN_CLIP;
      c.in = Math.max(0, Math.min(src, hi));
    } else if (edge === "out") {
      let v = Math.max(c.in + MIN_CLIP, src);
      if (partLen !== null && partLen !== undefined) v = Math.min(v, Number(partLen));
      c.out = v;
    } else throw new Error("edge is 'in' or 'out'");
    return withClips(edits, clips);
  }
  function trimTo(edits, t, side) {
    if (side !== "start" && side !== "end") throw new Error("side is 'start' or 'end'");
    const at = locate(edits, t);
    if (!at) return withClips(edits, edits.clips || []);
    const c = program(edits)[at.i];
    t = Math.min(Math.max(Number(t), c.off), c.off + c.len);
    return side === "start" ? cutRange(edits, c.off, t) : cutRange(edits, t, c.off + c.len);
  }
  function setCrop(edits, crop) {
    const e = withClips(edits, edits.clips || []);
    e.crop = clampCrop(crop);
    return e;
  }

  // ---------------------------------------------------------------- undo / redo (the Timeline's edit history)
  // record(before) right before every change; undo(current) / redo(current) return the state to show, or null.
  class History {
    constructor(limit = 200) { this.limit = limit; this.past = []; this.future = []; }
    record(before) { this.past.push(JSON.stringify(before === undefined ? null : before)); if (this.past.length > this.limit) this.past.shift(); this.future = []; }
    undo(current) { if (!this.past.length) return null; this.future.push(JSON.stringify(current === undefined ? null : current)); return { state: JSON.parse(this.past.pop()) }; }
    redo(current) { if (!this.future.length) return null; this.past.push(JSON.stringify(current === undefined ? null : current)); return { state: JSON.parse(this.future.pop()) }; }
    get canUndo() { return this.past.length > 0; }
    get canRedo() { return this.future.length > 0; }
    clear() { this.past = []; this.future = []; }
  }

  return {
    SCHEMA_VERSION, FRAME_W, FRAME_H, MIN_CLIP, MIN_CROP, ASPECTS, r3,
    partsOf, defaultClips, empty, clampCrop, cropPreset, normalize, migrate, isIdentity, sessionEdits,
    clipLen, program, total, locate, toProgram, toProgramNearest, split, deleteClip, cutRange, trim, trimTo, setCrop, History,
  };
});
