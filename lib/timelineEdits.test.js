// The Studio Timeline's edit model (khordegir-studio/khordegir/live_ui/timeline-edits.js): trim, split, ripple delete,
// cut a range, crop, undo/redo and the session-file migration. The Python twin (khordegir/timeline_edits.py) runs the
// same shared cases in khordegir-studio/tests/test_timeline_edits.py, which also compares the two outputs.
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const studio = path.join(here, "..", "khordegir-studio");
await import(path.join(studio, "khordegir", "live_ui", "timeline-edits.js"));
const E = globalThis.KhTimelineEdits;
const FX = JSON.parse(fs.readFileSync(path.join(studio, "tests", "fixtures", "timeline_edits_cases.json"), "utf8"));
const parts = E.partsOf(FX.session);
const clips = (e) => e.clips.map((c) => [c.part, c.in, c.out]);

function apply(e, [name, ...a]) {
  return {
    split: () => E.split(e, a[0]), delete: () => E.deleteClip(e, a[0]), cut: () => E.cutRange(e, a[0], a[1]),
    trim: () => E.trim(e, a[0], a[1], a[2], a.length > 3 ? a[3] : null), trim_to: () => E.trimTo(e, a[0], a[1]),
    crop: () => E.setCrop(e, a[0]), crop_preset: () => E.setCrop(e, E.cropPreset(a[0])),
  }[name]();
}

test("timeline edits: every shared case (split, trim, ripple delete, range cut, crop)", () => {
  for (const c of FX.cases) {
    let e = E.empty(parts);
    for (const op of c.ops) {
      const before = JSON.stringify(e);
      e = apply(e, op);
      assert.notEqual(e, undefined, c.name);
      assert.ok(before.length > 0);
    }
    assert.deepEqual(clips(e), c.clips, c.name);
    assert.ok(Math.abs(E.total(e) - c.total) < 1e-9, c.name);
    assert.deepEqual(e.crop, c.crop, c.name);
  }
});

test("timeline edits: operations are pure (the input edits are never changed)", () => {
  const e = E.empty(parts), snap = JSON.stringify(e);
  E.split(e, 3); E.deleteClip(e, 0); E.cutRange(e, 1, 2); E.trim(e, 0, "in", 1); E.trimTo(e, 12, "end"); E.setCrop(e, E.cropPreset("1:1"));
  assert.equal(JSON.stringify(e), snap);
});

test("timeline edits: migration keeps old sessions unchanged and reads v1", () => {
  for (const c of FX.normalize) {
    const m = E.migrate(c.session);
    assert.deepEqual(m.edits ? clips(m.edits) : null, c.clips, c.name);
    assert.equal(E.isIdentity(m.edits || null, E.partsOf(c.session)), c.identity, c.name);
  }
  const old = { name: "s1", segments: [{ name: "take-001.webm", duration: 3, keep: null }], flags: [] };
  assert.deepEqual(E.migrate(old), old);
  assert.equal(E.sessionEdits(old), null);
  assert.throws(() => E.migrate({ segments: [], edits: { v: 2 } }), /schema v2/);
});

test("timeline edits: locate / toProgram map program time and part time both ways", () => {
  const base = E.empty(parts);
  for (const l of FX.locate) assert.deepEqual(E.locate(base, l.t), { i: l.i, part: l.part, src: l.src });
  const e = E.cutRange(base, 8, 11);
  assert.equal(E.toProgram(e, "A.webm", 4), 4);
  assert.equal(E.toProgram(e, "A.webm", 9), null);
  assert.equal(E.toProgram(e, "B.webm", 3), 10);
});

test("timeline edits: undo / redo walk the edit history both ways, a new edit clears redo", () => {
  const h = new E.History();
  let e = E.empty(parts);
  const s0 = e;
  h.record(e); e = E.split(e, 12);           // 3 clips
  h.record(e); e = E.deleteClip(e, 2);       // cut the end
  h.record(e); e = E.setCrop(e, E.cropPreset("9:16"));
  assert.equal(E.total(e), 12);
  let u = h.undo(e); e = u.state;             // crop undone
  assert.equal(e.crop, null);
  u = h.undo(e); e = u.state;                 // delete undone
  assert.equal(e.clips.length, 3);
  u = h.undo(e); e = u.state;                 // split undone
  assert.deepEqual(e, s0);
  assert.equal(h.undo(e), null);              // nothing more to undo
  assert.ok(h.canRedo);
  e = h.redo(e).state; e = h.redo(e).state;   // split + delete again
  assert.equal(E.total(e), 12);
  h.record(e); e = E.trimTo(e, 1, "start");   // a new edit …
  assert.equal(h.canRedo, false);             // … drops what could be redone
  assert.equal(h.redo(e), null);
  assert.equal(E.total(h.undo(e).state), 12);
});
