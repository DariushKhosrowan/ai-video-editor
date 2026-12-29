"use strict";
// Export when plugged in, desktop side (lib/acpower.js): powerMonitor → POST /live/power.
const test = require("node:test");
const assert = require("node:assert");
const { AcPower } = require("../lib/acpower");

function rig({ battery = true, base = "http://127.0.0.1:9", started = [] } = {}) {
  const posts = [], logs = [], timers = [];
  const handlers = {};
  const monitor = {
    battery,
    on(ev, fn) { handlers[ev] = fn; },
    removeListener(ev) { delete handlers[ev]; },
    isOnBatteryPower() { return this.battery; },
  };
  const st = { base, started, down: false };
  const ac = new AcPower({
    monitor, getBase: () => st.base, log: (m) => logs.push(m),
    post: async (url, body) => { if (st.down) throw new Error("down"); posts.push([url, body]); return { state: body.onBattery ? "battery" : "ac", started: st.started }; },
    setInterval: (fn, ms) => { timers.push({ fn, ms }); return timers.length; },
    clearInterval: (id) => { timers[id - 1] = null; },
  });
  return { ac, monitor, handlers, posts, logs, timers, st };
}
const tick = () => new Promise((r) => setImmediate(r));

test("start: sends isOnBatteryPower() to the Studio server and refreshes it every minute", async () => {
  const { ac, posts, timers, monitor } = rig({ battery: true });
  ac.start(); await tick();
  assert.deepEqual(posts[0], ["http://127.0.0.1:9/live/power", { onBattery: true, source: "desktop" }]);
  assert.equal(timers[0].ms, 60000);
  monitor.battery = false;
  timers[0].fn(); await tick();
  assert.deepEqual(posts[1][1], { onBattery: false, source: "desktop" });
});

test("on-ac: tells the server at once (it starts the exports waiting for power) and logs what started", async () => {
  const { ac, handlers, posts, logs } = rig({ battery: true, started: ["ex-abc"] });
  ac.start(); await tick();
  handlers["on-ac"](); await tick();
  assert.deepEqual(posts.at(-1)[1], { onBattery: false, source: "desktop" });
  assert.ok(logs.some((l) => /plugged in — started ex-abc/.test(l)), logs.join("\n"));
  handlers["on-battery"](); await tick();
  assert.deepEqual(posts.at(-1)[1], { onBattery: true, source: "desktop" });
});

test("no Studio server yet: nothing is sent; a server that does not answer never throws", async () => {
  const { ac, posts, st, logs } = rig({ base: "" });
  ac.start(); await tick();
  assert.equal(posts.length, 0);
  st.base = "http://127.0.0.1:9"; st.down = true;
  assert.equal(await ac.send(true), null);
  assert.ok(logs.some((l) => /could not tell/.test(l)));
});

test("stop: listeners and the refresh timer are removed", async () => {
  const { ac, handlers, timers } = rig();
  ac.start(); await tick();
  ac.stop();
  assert.equal(Object.keys(handlers).length, 0);
  assert.equal(timers[0], null);
});

test("a monitor without isOnBatteryPower reads unknown and sends nothing", async () => {
  const posts = [];
  const ac = new AcPower({ monitor: { on() {} }, getBase: () => "http://x", post: async (u, b) => { posts.push(b); return {}; }, setInterval: () => 1, clearInterval: () => {} });
  assert.equal(ac.read(), null);
  ac.start(); await tick();
  assert.equal(posts.length, 0);
});
