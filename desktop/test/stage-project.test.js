"use strict";
/* The off-screen recording stage must always show the OPEN project's slides: before the fix it was keyed by the server
   URL only, so after File → Open project (server switched in place, or restarted on the same port) it kept the first
   project's slides and every take recorded them. Electron is stubbed: a fake BrowserWindow reports the project its
   page loaded (the real stage.html exposes window.liveStage.project). */
const test = require("node:test");
const assert = require("node:assert");
const Module = require("module");

const loaded = []; // every URL a stage window loaded
let serverProject = "/v/a"; // what the studio server has open (the stage page loads its beats from it)
class FakeWin {
  constructor() { this.destroyed = false; this.project = ""; this.webContents = {
    setFrameRate() {}, setAudioMuted() {}, on() {}, stopPainting() {}, startPainting() {}, invalidate() {},
    executeJavaScript: async () => this.project,
  }; }
  setContentSize() {}
  async loadURL(url) { loaded.push(url); this.project = serverProject; }
  isDestroyed() { return this.destroyed; }
  destroy() { this.destroyed = true; }
}
const realLoad = Module._load;
Module._load = function (req, ...rest) { return req === "electron" ? { BrowserWindow: FakeWin } : realLoad.call(this, req, ...rest); };
const { NativeRecorder, stageUrlFor, samePath } = require("../lib/recorder");
Module._load = realLoad;

test("stage URL carries the project, so another project never reuses a warm stage", () => {
  assert.notEqual(stageUrlFor("http://127.0.0.1:8765", "/v/a"), stageUrlFor("http://127.0.0.1:8765", "/v/b"));
  assert.match(stageUrlFor("http://127.0.0.1:8765", "/v/b"), /[?&]project=%2Fv%2Fb$/);
  assert.ok(samePath("/v/b/", "/v/b"));
});

test("warmStage reloads the stage when the project changes on the same server URL", async () => {
  loaded.length = 0; serverProject = "/v/a";
  const r = new NativeRecorder();
  await r.warmStage("http://127.0.0.1:8765", "/v/a");
  await r.warmStage("http://127.0.0.1:8765", "/v/a"); // same project: stays warm
  assert.equal(loaded.length, 1);
  serverProject = "/v/b"; // File → Open project b (or the server restarted on the same port for b)
  await r.warmStage("http://127.0.0.1:8765", "/v/b");
  assert.equal(loaded.length, 2);
  assert.equal(await r.stageProject(0), "/v/b");
});

test("ensureStage reloads a stage that still shows another project's slides before a take", async () => {
  loaded.length = 0; serverProject = "/v/a";
  const r = new NativeRecorder({ log: () => {} });
  await r.warmStage("http://127.0.0.1:8765", "/v/b"); // URL says b, but the page loaded a's beats (stale server)
  assert.equal(await r.stageProject(0), "/v/a");
  serverProject = "/v/b";
  await r.ensureStage("http://127.0.0.1:8765", "/v/b");
  assert.equal(await r.stageProject(0), "/v/b");
  assert.equal(loaded.length, 2);
  serverProject = "/v/a"; r.disposeStage(); // the server really has a open: refuse to record b's take with a's slides
  await assert.rejects(r.ensureStage("http://127.0.0.1:8765", "/v/b"), /shows \/v\/a, not \/v\/b/);
});

test("ensureStage returns the project the stage confirmed, and refuses a stage that cannot say (recorder api 2)", async () => {
  const { RECORDER_API } = require("../lib/recorder");
  assert.equal(RECORDER_API, 2);
  loaded.length = 0; serverProject = "/v/b";
  const r = new NativeRecorder({ log: () => {} });
  assert.equal(await r.ensureStage("http://127.0.0.1:8765", "/v/b"), "/v/b");
  await assert.rejects(r.ensureStage("http://127.0.0.1:8765", ""), /did not say which project/);
  serverProject = ""; r.disposeStage(); // a stage page that never reports its project (old page / failed beats load)
  const t0 = Date.now();
  await assert.rejects(r.ensureStage("http://127.0.0.1:8765", "/v/b"), /did not report which project/);
  assert.ok(Date.now() - t0 < 20000);
});
