// Presenter Studio — pure layout / framing / camera-error rules of khordegir-studio/khordegir/live_ui/presenter/presenter-core.js
// (the browser file is a classic script exporting through module.exports, so it is run here in a small vm sandbox).
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PRES = path.join(ROOT, "khordegir-studio", "khordegir");
function loadCore() {
  const module = { exports: {} };
  vm.runInNewContext(fs.readFileSync(path.join(PRES, "live_ui", "presenter", "presenter-core.js"), "utf8"), { module, globalThis: {} }, { filename: "presenter-core.js" });
  const PC = module.exports;
  PC.setPresets(JSON.parse(fs.readFileSync(path.join(PRES, "assets", "presenter", "presets.json"), "utf8")));
  return PC;
}
const PC = loadCore();
const LAYOUTS = ["corner", "side", "full"];
const PERSON = [0.35, 0.12, 0.65, 1.0]; // a webcam framing: head near the top, cut at the waist
const WHOLE = [0, 0, 1, 1];             // no white wall (uncalibrated room / the fake camera): all of it is foreground

test("every layout puts the presenter on screen, with and without auto-frame", () => {
  for (const look of ["corner-bubble", "dark-studio", "calm-study", "library-window", "slide"]) {
    for (const layout of LAYOUTS) {
      const st = PC.applySpec(PC.initialState({}), { look, layout });
      for (const bbox of [PERSON, WHOLE, [0.3, 0.12, 0.7, 1.0] /* auto-frame off */]) {
        const r = PC.frameTarget(bbox, 1280, 720, st);
        const vis = PC.visibleFraction(r);
        assert.ok(vis > 0.04, `${look}/${layout}/${bbox}: presenter covers only ${vis}`);
        // full / side: the person's centre lands inside the frame; corner: the head (the bubble shows head + shoulders)
        // lands inside the bubble
        const cx = r.x + ((bbox[0] + bbox[2]) / 2) * r.w;
        const cy = r.y + (layout === "corner" ? bbox[1] + 0.1 * (bbox[3] - bbox[1]) : (bbox[1] + bbox[3]) / 2) * r.h;
        assert.ok(cx > 0 && cx < PC.W && cy > 0 && cy < PC.H, `${look}/${layout}/${bbox}: person off screen (${cx}, ${cy})`);
        if (layout === "corner") {
          const [bx, by, bw, bh] = PC.cornerBox(st.pos, st.size);
          assert.ok(cx >= bx && cx <= bx + bw && cy >= by && cy <= by + bh, `${look}/corner: head outside the bubble`);
        }
      }
    }
  }
});

test("a speck of matte noise is not framed as a person (it pushed him off screen)", () => {
  const st = PC.applySpec(PC.initialState({}), { layout: "full", look: "dark-studio" });
  const speck = [0.0, 0.0, 0.03, 0.06]; // a lamp in the corner of the room
  assert.equal(PC.plausiblePerson(speck), false);
  assert.equal(PC.plausiblePerson(PERSON), true);
  assert.equal(PC.plausiblePerson(null), false);
  assert.equal(PC.plausiblePerson([0, 0, NaN, 1]), false);
  const r = PC.frameTarget(speck, 1280, 720, st), centred = PC.frameTarget([0.3, 0.15, 0.7, 1.0], 1280, 720, st);
  assert.deepEqual(r, centred);
  // the camera's centre (where the person stands) is inside the frame
  const cx = r.x + 0.5 * r.w, cy = r.y + 0.5 * r.h;
  assert.ok(cx > 0 && cx < PC.W && cy > 0 && cy < PC.H);
});

test("visibleFraction", () => {
  assert.equal(PC.visibleFraction({ x: 0, y: 0, w: 1920, h: 1080 }), 1);
  assert.equal(PC.visibleFraction({ x: 1920, y: 0, w: 500, h: 500 }), 0);
  assert.equal(PC.visibleFraction({ x: -960, y: 0, w: 1920, h: 1080 }), 0.5);
  assert.equal(PC.visibleFraction(null), 0);
  assert.equal(PC.visibleFraction({ x: 0, y: 0, w: 0, h: 10 }), 0);
});

test("going full screen from the corner bubble shows his own room, blurred; layouts keep sane positions", () => {
  let st = PC.initialState({});
  assert.equal(st.layout, "corner");
  st = PC.applySpec(st, { layout: "full" });
  // since the camera-cutout upgrade (2026-12-30): his real room, softly blurred, unless a background is named
  assert.equal(st.bg, "room-blur");
  assert.equal(PC.applySpec(PC.initialState({}), { layout: "full", bg: "set:dark-studio" }).bg, "set:dark-studio");
  assert.ok(["left", "right", "center"].includes(st.pos));
  st = PC.applySpec(st, { layout: "corner" });
  assert.ok(["tl", "tr", "bl", "br"].includes(st.pos));
  assert.equal(PC.normalizeLayout("fullscreen"), "full");
  assert.equal(PC.normalizeLayout(false), "off");
});

test("camera errors become one plain message each", () => {
  const E = (name, message) => Object.assign(new Error(message), { name });
  const cases = [
    [E("NotAllowedError", "Permission denied"), "denied"],
    [E("SecurityError", "blocked"), "denied"],
    [E("NotFoundError", "Requested device not found"), "no-device"],
    [E("OverconstrainedError", ""), "no-device"],
    [E("NotReadableError", "Could not start video source"), "in-use"],
    [E("AbortError", "Starting videoinput failed"), "in-use"],
    [E("NotSupportedError", "Not supported"), "unsupported"],
    [E("WebGL", "WebGL2 unavailable: context lost"), "webgl"],
    [E("Weird", "something else"), "unknown"],
  ];
  for (const [err, code] of cases) {
    const i = PC.cameraErrorInfo(err);
    assert.equal(i.code, code, `${err.name}: ${i.code}`);
    assert.ok(i.title && i.message, "title + message");
    assert.ok(i.detail.includes(err.name), "keeps the browser's own words");
  }
  assert.match(PC.cameraErrorInfo(E("NotReadableError", "x")).message, /another app/);
  assert.equal(PC.cameraErrorInfo(null).code, "unknown");
});
