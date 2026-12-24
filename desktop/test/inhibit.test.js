"use strict";
/* The shutdown / sleep inhibitor: acquired while a job runs, refreshed, released when none does (all mocked). */
const test = require("node:test");
const assert = require("node:assert");
const { EventEmitter } = require("node:events");
const { Inhibitor, reasonFor, windowsShutdownBlock } = require("../lib/inhibit");

function fakes() {
  const calls = { start: [], stop: [], spawn: [], kill: [] };
  const blocker = { start: (t) => { calls.start.push(t); return 7; }, stop: (id) => calls.stop.push(id) };
  const kids = [];
  const spawnImpl = (cmd, args) => { const c = new EventEmitter(); c.kill = (s) => calls.kill.push([kids.indexOf(c), s]); kids.push(c); calls.spawn.push([cmd, args]); return c; };
  let t = 0;
  return { calls, blocker, spawnImpl, kids, now: () => t, tick: (ms) => { t += ms; } };
}

test("reasonFor names the running job, its % and the rest", () => {
  assert.strictEqual(reasonFor([]), "");
  assert.strictEqual(reasonFor([{ state: "done", out: "a.mp4" }]), "");
  assert.strictEqual(reasonFor([{ state: "running", kind: "export", out: "ep3.mp4", pct: 45.6 }]), "Exporting ep3.mp4 — 45%");
  assert.strictEqual(reasonFor([{ state: "queued", kind: "export", title: "E" }, { state: "running", kind: "upload", out: "ep2.mp4", pct: 3 }]),
    "Uploading ep2.mp4 — 3% (and 1 more)");
});

test("Linux: power save blocker + systemd-inhibit block lock for the life of the job, released when done", () => {
  const f = fakes();
  const inh = new Inhibitor({ blocker: f.blocker, platform: "linux", spawnImpl: f.spawnImpl, now: f.now });
  assert.strictEqual(inh.update("Exporting a.mp4 — 1%"), true);
  assert.deepStrictEqual(f.calls.start, ["prevent-app-suspension"]);
  assert.strictEqual(f.calls.spawn.length, 1);
  const [cmd, args] = f.calls.spawn[0];
  assert.strictEqual(cmd, "systemd-inhibit");
  assert.deepStrictEqual(args, ["--what=shutdown:sleep:idle", "--who=Khordegir Studio", "--why=Exporting a.mp4 — 1%", "--mode=block", "sleep", "infinity"]);
  // the % changes: refreshed at most every 30 s (new lock first, then the old one let go)
  inh.update("Exporting a.mp4 — 2%");
  assert.strictEqual(f.calls.spawn.length, 1);
  f.tick(31000);
  inh.update("Exporting a.mp4 — 40%");
  assert.strictEqual(f.calls.spawn.length, 2);
  assert.deepStrictEqual(f.calls.kill, [[0, "SIGTERM"]]);
  assert.match(f.calls.spawn[1][1][2], /40%/);
  assert.strictEqual(f.calls.start.length, 1);  // one blocker for the whole batch
  inh.update("");
  assert.deepStrictEqual(f.calls.stop, [7]);
  assert.deepStrictEqual(f.calls.kill, [[0, "SIGTERM"], [1, "SIGTERM"]]);
  assert.strictEqual(inh.held, false);
});

test("Linux: a block lock polkit refuses falls back to a delay lock", () => {
  const f = fakes();
  const inh = new Inhibitor({ blocker: f.blocker, platform: "linux", spawnImpl: f.spawnImpl, now: f.now });
  inh.update("Uploading b.mp4 — 9%");
  f.kids[0].emit("exit", 1);  // refused at once
  assert.strictEqual(f.calls.spawn.length, 2);
  assert.ok(f.calls.spawn[1][1].includes("--mode=delay"));
  inh.release();
});

test("Windows: ShutdownBlockReasonCreate with the reason, destroyed on release; macOS: only the blocker", () => {
  const f = fakes();
  const seen = [];
  const winBlock = { create: (r) => { seen.push(["create", r]); return true; }, destroy: () => seen.push(["destroy"]) };
  const inh = new Inhibitor({ blocker: f.blocker, platform: "win32", spawnImpl: f.spawnImpl, winBlock, now: f.now });
  inh.update("Exporting c.mp4 — 45%");
  inh.release();
  assert.deepStrictEqual(seen, [["create", "Exporting c.mp4 — 45%"], ["destroy"]]);
  assert.strictEqual(f.calls.spawn.length, 0);
  const g = fakes();
  const mac = new Inhibitor({ blocker: g.blocker, platform: "darwin", spawnImpl: g.spawnImpl, now: g.now });
  mac.update("Exporting d — 1%");
  assert.strictEqual(g.calls.spawn.length, 0);
  assert.strictEqual(mac.held, true);
  mac.release();
  assert.deepStrictEqual(g.calls.stop, [7]);
  // without the optional koffi module there is no native call (null), never a crash
  assert.strictEqual(windowsShutdownBlock(() => null, () => { throw new Error("no koffi"); }), null);
});
