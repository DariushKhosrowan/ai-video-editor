"use strict";
// Upload-only mode, desktop side (lib/powermode.js): throttling, the parked recording stage, the suspension blocker.
const test = require("node:test");
const assert = require("node:assert");
const { PowerMode } = require("../lib/powermode");

function rig({ running = [], recording = false } = {}) {
  const calls = [];
  const blocker = {
    n: 0, live: new Set(),
    start(type) { calls.push(["block", type]); const id = ++this.n; this.live.add(id); return id; },
    stop(id) { calls.push(["unblock", id]); this.live.delete(id); },
    isStarted(id) { return this.live.has(id); },
  };
  const win = { isDestroyed: () => false, webContents: { setBackgroundThrottling: (v) => calls.push(["throttle", v]) } };
  const recorder = {
    job: recording ? {} : null, stageWin: {},
    disposeStage() { calls.push(["dispose"]); this.stageWin = null; },
    async warmStage(base, project) { calls.push(["warm", base, project]); this.stageWin = {}; },
  };
  const state = { running, timers: [] };
  const pm = new PowerMode({
    blocker, getWin: () => win, recorder: () => recorder,
    studioUrl: () => "http://127.0.0.1:9", project: () => "/p/demo",
    fetchJson: async (url) => { calls.push(["fetch", url]); if (state.down) throw new Error("down"); return { running: state.running }; },
    setInterval: (fn, ms) => { state.timers.push({ fn, ms }); return state.timers.length; },
    clearInterval: (id) => { state.timers[id - 1] = null; },
  });
  return { pm, calls, blocker, recorder, state };
}

test("enter: throttles the window, parks the stage, blocks suspension while an upload runs", async () => {
  const { pm, calls, blocker, recorder, state } = rig({ running: [{ id: "a", lane: "upload" }] });
  const r = await pm.enter();
  assert.equal(r.ok, true); assert.equal(r.on, true); assert.equal(r.parked, true); assert.equal(r.blocking, true);
  assert.deepEqual(calls.find((c) => c[0] === "throttle"), ["throttle", true]);
  assert.ok(calls.some((c) => c[0] === "dispose")); assert.equal(recorder.stageWin, null);
  assert.deepEqual(calls.find((c) => c[0] === "block"), ["block", "prevent-app-suspension"]);
  assert.equal(calls.find((c) => c[0] === "fetch")[1], "http://127.0.0.1:9/live/jobs");
  assert.equal(blocker.live.size, 1);
  assert.equal(state.timers.length, 1); assert.ok(state.timers[0].ms >= 5000);
  // entering twice does nothing more
  await pm.enter();
  assert.equal(calls.filter((c) => c[0] === "block").length, 1);
});

test("the blocker is held only while jobs run", async () => {
  const { pm, blocker, state } = rig({ running: [] });
  await pm.enter();
  assert.equal(blocker.live.size, 0, "no job, no blocker");
  state.running = [{ id: "u" }];
  await state.timers[0].fn(); await new Promise((r) => setImmediate(r));
  assert.equal(blocker.live.size, 1);
  state.running = [];
  await pm.check();
  assert.equal(blocker.live.size, 0, "the last upload ended: the computer may sleep again");
  state.down = true;  // an unreachable server never keeps the computer awake
  await pm.check();
  assert.equal(blocker.live.size, 0);
});

test("exit (Resume app): un-throttles, releases the blocker, warms the stage for the open project", async () => {
  const { pm, calls, blocker, recorder, state } = rig({ running: [{ id: "a" }] });
  await pm.enter();
  const r = await pm.exit("resume");
  assert.equal(r.on, false); assert.equal(r.parked, false); assert.equal(r.blocking, false);
  assert.equal(blocker.live.size, 0);
  assert.deepEqual(calls.filter((c) => c[0] === "throttle").map((c) => c[1]), [true, false]);
  assert.deepEqual(calls.find((c) => c[0] === "warm"), ["warm", "http://127.0.0.1:9", "/p/demo"]);
  assert.ok(recorder.stageWin);
  assert.equal(state.timers[0], null, "the poll stopped");
  // a second exit is a no-op (no second warm)
  await pm.exit();
  assert.equal(calls.filter((c) => c[0] === "warm").length, 1);
});

test("refused while a take records (the stage stays warm)", async () => {
  const { pm, calls } = rig({ recording: true });
  const r = await pm.enter();
  assert.equal(r.ok, false); assert.equal(pm.on, false);
  assert.ok(!calls.some((c) => c[0] === "dispose" || c[0] === "throttle" || c[0] === "block"));
});

test("dispose (quit): lets go of the blocker without warming anything", async () => {
  const { pm, calls, blocker } = rig({ running: [{ id: "a" }] });
  await pm.enter();
  pm.dispose();
  assert.equal(blocker.live.size, 0);
  assert.ok(!calls.some((c) => c[0] === "warm"));
});
