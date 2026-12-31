"use strict";
/* A Windows shutdown / log-off, logind PrepareForShutdown or SIGTERM: never vetoed; children killed, then exit. */
const test = require("node:test");
const assert = require("node:assert");
const { EventEmitter } = require("node:events");
const { makeSessionEnd, attachWindow } = require("../lib/sessionend");
const { Inhibitor } = require("../lib/inhibit");

test("session-end never calls preventDefault, kills the children, releases the lock, then exits", async () => {
  const order = [];
  const kids = new Set(["python-studio", "ffmpeg"]);
  // a real inhibitor (spawn mocked) holding a lock for a running upload
  const procs = [];
  const inh = new Inhibitor({ platform: "linux", monitor: false, parentPid: 1,
    spawnImpl: () => { const c = new EventEmitter(); c.alive = true; procs.push(c); return c; },
    killImpl: (c) => { if (c.alive) { c.alive = false; c.emit("exit"); } } });
  inh.update("Uploading take.mp4 — 82%");
  assert.strictEqual(procs.filter((c) => c.alive).length, 1);
  const end = makeSessionEnd({
    exit: (code) => order.push(`exit ${code}`), log: () => {},
    steps: [
      async () => { inh.release(); order.push("inhibitor released"); },
      async () => { kids.delete("ffmpeg"); order.push("recorder stopped"); },
      async () => { throw new Error("server already gone"); },          // a failing step never stops the rest
      async () => { kids.delete("python-studio"); order.push("server stopped"); },
    ],
  });
  const win = new EventEmitter();
  attachWindow(win, end);
  let prevented = 0;
  const ev = { preventDefault: () => { prevented += 1; }, reasons: ["shutdown"] };
  win.emit("query-session-end", ev);
  win.emit("session-end", ev);
  win.emit("session-end", ev);  // a second window / event: runs once
  assert.strictEqual(await end("again"), "clean");
  assert.strictEqual(prevented, 0);
  assert.deepStrictEqual(order, ["inhibitor released", "recorder stopped", "server stopped", "exit 0"]);
  assert.strictEqual(kids.size, 0);
  assert.strictEqual(procs.filter((c) => c.alive).length, 0);
});

test("a hanging step cannot keep the computer waiting: exit at the deadline", async () => {
  const exits = [];
  let fire;
  const end = makeSessionEnd({ exit: (c) => exits.push(c), steps: [() => new Promise(() => {})], setTimer: (fn) => { fire = fn; return 1; }, clearTimer: () => {} });
  const p = end("SIGTERM");
  fire();
  assert.strictEqual(await p, "deadline");
  assert.deepStrictEqual(exits, [0]);
});

test("main.js never refuses a session end", () => {
  const src = require("node:fs").readFileSync(require("node:path").join(__dirname, "..", "main.js"), "utf8");
  assert.ok(!/session-end[^\n]*preventDefault/.test(src));
  assert.ok(/attachSessionEnd\(jobsWin/.test(src) && /attachSessionEnd\(mainWin/.test(src));
});
