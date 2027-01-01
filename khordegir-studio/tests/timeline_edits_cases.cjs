// Runs tests/fixtures/timeline_edits_cases.json through live_ui/timeline-edits.js and prints the results as JSON,
// so tests/test_timeline_edits.py can check the JS twin gives exactly what khordegir/timeline_edits.py gives.
"use strict";
const path = require("path");
const fs = require("fs");
const mod = require(path.join(__dirname, "..", "khordegir", "live_ui", "timeline-edits.js"));
const E = globalThis.KhTimelineEdits || mod; // loaded as an ES module under the repo's "type": "module"
const fx = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures", "timeline_edits_cases.json"), "utf8"));

function apply(edits, op) {
  const [name, ...a] = op;
  switch (name) {
    case "split": return E.split(edits, a[0]);
    case "delete": return E.deleteClip(edits, a[0]);
    case "cut": return E.cutRange(edits, a[0], a[1]);
    case "trim": return E.trim(edits, a[0], a[1], a[2], a.length > 3 ? a[3] : null);
    case "trim_to": return E.trimTo(edits, a[0], a[1]);
    case "crop": return E.setCrop(edits, a[0]);
    case "crop_preset": return E.setCrop(edits, E.cropPreset(a[0]));
    default: throw new Error("unknown op " + name);
  }
}
const parts = E.partsOf(fx.session);
const out = { cases: [], normalize: [], locate: [] };
for (const c of fx.cases) {
  let e = E.empty(parts);
  for (const op of c.ops) e = apply(e, op);
  out.cases.push({ name: c.name, clips: e.clips.map((k) => [k.part, k.in, k.out]), total: E.total(e), crop: e.crop });
}
for (const c of fx.normalize) {
  const m = E.migrate(c.session);
  out.normalize.push({ name: c.name, clips: m.edits ? m.edits.clips.map((k) => [k.part, k.in, k.out]) : null,
    identity: E.isIdentity(m.edits || null, E.partsOf(c.session)) });
}
const base = E.empty(parts);
for (const l of fx.locate) out.locate.push(E.locate(base, l.t));
process.stdout.write(JSON.stringify(out));
