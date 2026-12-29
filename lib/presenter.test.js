import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  applyPresenterToSlide,
  effectiveLayout,
  normalizePresenter,
  resolvePresenter,
} from "./presenter.js";
import { Project } from "./project.js";
import { generateStepsDataLua, stepsForObs } from "./obsExport.js";
import { applyLiveCommand, createLiveRoom, getPublicRoomState } from "./liveRoom.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = path.resolve(__dirname, "..", "khordegir-studio", "khordegir");

function makeProject(presenter) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "presenter-"));
  const doc = [
    "title: Demo",
    "theme: english-convey",
    presenter !== undefined ? `presenter: ${presenter}` : "",
    "slides:",
    "  - template: title_card",
    "    title: Hello",
    "    layout: SCAM",
    "    say: Opening line.",
    "  - template: cam",
    "    say: Just me on camera. More words.",
    "  - template: big_number",
    "    number: '31.8'",
    "    layout: SLIDE",
    "    say: A number.",
  ].filter(Boolean).join("\n");
  fs.writeFileSync(path.join(dir, "video.yaml"), doc + "\n");
  return new Project(dir, PKG_ROOT);
}

test("normalizePresenter maps spellings to visible|hidden", () => {
  assert.equal(normalizePresenter(undefined), "visible");
  assert.equal(normalizePresenter("hidden"), "hidden");
  assert.equal(normalizePresenter("Hide-Me"), "hidden");
  assert.equal(normalizePresenter(false), "hidden");
  assert.equal(normalizePresenter("مخفی"), "hidden");
  assert.equal(normalizePresenter({ visible: false }), "hidden");
  assert.equal(normalizePresenter("show"), "visible");
  assert.equal(resolvePresenter("visible", "hidden"), "hidden");
  assert.equal(resolvePresenter("hidden", null), "hidden");
});

test("effectiveLayout turns SCAM/CAM into SLIDE only when hidden", () => {
  assert.equal(effectiveLayout("SCAM", "hidden"), "SLIDE");
  assert.equal(effectiveLayout("CAM", "hidden"), "SLIDE");
  assert.equal(effectiveLayout("SCAM", "visible"), "SCAM");
  assert.equal(effectiveLayout("CAM"), "CAM");
});

test("camera-only slide gets a full-frame visual when hidden", () => {
  const s = applyPresenterToSlide({ template: "cam", say: "Just me. More." }, "hidden");
  assert.equal(s.template, "kinetic_text");
  assert.equal(s.layout, "SLIDE");
  assert.equal(s.text, "Just me.");
  assert.equal(s.say, "Just me. More.");
  const custom = applyPresenterToSlide({ template: "cam", say: "x", hidden_text: "*Card*" }, "hidden");
  assert.equal(custom.text, "*Card*");
});

test("Project + OBS steps: default keeps camera scenes", () => {
  const pr = makeProject();
  assert.equal(pr.presenter, "visible");
  const steps = stepsForObs(pr);
  assert.deepEqual(steps.map((s) => s.layout), ["SCAM", "CAM", "SLIDE"]);
});

test("Project + OBS steps: presenter hidden = only full-frame SLIDE steps, narration kept", () => {
  const pr = makeProject("hidden");
  assert.equal(pr.presenter, "hidden");
  const steps = stepsForObs(pr);
  assert.deepEqual(steps.map((s) => s.layout), ["SLIDE", "SLIDE", "SLIDE"]);
  assert.ok(steps.every((s) => s.presenter === "hidden" && s.slide > 0));
  assert.equal(steps[1].text, "Just me on camera. More words.");
  assert.equal(pr.slides[1].template, "kinetic_text");
  const lua = generateStepsDataLua(steps);
  assert.match(lua, /presenter = hidden/);
  assert.doesNotMatch(lua, /layout="(SCAM|CAM)"/);
});

test("live room: presenter:set forces SLIDE for camera layouts and overlay", () => {
  const room = createLiveRoom("demo");
  assert.equal(getPublicRoomState(room).presenter, "visible");
  applyLiveCommand(room, { type: "presenter:set", payload: { presenter: "hidden" } });
  assert.equal(room.presenter, "hidden");
  assert.equal(room.layout, "SLIDE");
  for (const lay of ["SCAM", "CAM", "OVERLAY"]) {
    applyLiveCommand(room, { type: "layout:set", payload: { layout: lay } });
    assert.equal(room.layout, "SLIDE");
  }
  applyLiveCommand(room, { type: "stage:sync", payload: { layout: "SCAM", presenter: "visible" } });
  assert.equal(room.layout, "SCAM");
  assert.equal(getPublicRoomState(room).presenter, "visible");
});
