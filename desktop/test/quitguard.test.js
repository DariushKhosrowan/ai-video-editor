"use strict";
/* The quit guard: an export / upload running in the Studio server is never killed by closing the window, App → Quit,
   Ctrl+Q, an update restart or a server restart without asking first: Keep working · Hide window · Stop the job. */
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { QuitGuard, describe, buttons, ask, runningJobs, stopJobs, jobLine } = require("../lib/quitguard");

const JOB = { id: "studio-a", title: "Finish → MP4", status: "running", kind: "upload", stoppable: true, step: "Upload + schedule on YouTube · Upload", stepNo: 2, stepsTotal: 2, pct: 42.4, eta: 190 };

function fakeFetch(running, calls) {
  return async (url, init) => {
    calls.push([url, init && init.method || "GET", init && init.body]);
    if (url.endsWith("/live/jobs")) return { json: async () => ({ jobs: [], running }) };
    if (/\/live\/run\/.+\/stop$/.test(url)) return { json: async () => ({ ok: true, stopped: true, status: "failed" }) };
    throw new Error("unexpected " + url);
  };
}
function fakeDialog(response, seen) {
  return { showMessageBox: async (a, b) => { seen.push(b || a); return { response }; } };
}
const WIN = { isDestroyed: () => false, isVisible: () => true };

test("the message names the step, % and ETA; Keep working is the default", () => {
  assert.strictEqual(jobLine(JOB), "Step 2/2 · Upload + schedule on YouTube · Upload · 42% · ETA 3:10");
  const d = describe([JOB]);
  assert.strictEqual(d.message, "An export/upload is running (Step 2/2 · Upload + schedule on YouTube · Upload · 42% · ETA 3:10). Quitting now would stop it.");
  assert.match(d.detail, /stays resumable/);
  const two = describe([JOB, Object.assign({}, JOB, { id: "b", title: "Export b", stepsTotal: 1, step: "Encode", pct: 10, eta: null })]);
  assert.match(two.message, /^2 exports\/uploads are running\. Quitting now would stop them\.$/);
  assert.match(two.detail, /• Export b: Encode · 10%/);
  assert.deepStrictEqual(buttons("quit", true), ["Keep working", "Hide window, keep running", "Quit when finished", "Stop the job and quit"]);
  assert.deepStrictEqual(buttons("quit", false), ["Keep working", "Quit when finished", "Stop the job and quit"]);
  assert.deepStrictEqual(buttons("restart", true), ["Keep working", "Restart when finished", "Stop the job and restart"]);
  assert.deepStrictEqual(buttons("server", true), ["Keep working", "Restart the server when finished", "Stop the job and continue"]);
  assert.match(d.detail, /Quit when finished: nothing stops now/);
  assert.match(describe([JOB], "server").message, /Restarting the Studio server/);
});

test("ask maps each button; Esc (cancelId) keeps working; a hidden window gets its own box", async () => {
  for (const [resp, want] of [[0, "keep"], [1, "hide"], [2, "later"], [3, "stop"]]) {
    const seen = [];
    assert.strictEqual(await ask(fakeDialog(resp, seen), WIN, [JOB]), want);
    assert.strictEqual(seen[0].defaultId, 0); assert.strictEqual(seen[0].cancelId, 0); assert.strictEqual(seen[0].type, "warning");
  }
  const calls = [];
  const dlg = { showMessageBox: async (...a) => { calls.push(a.length); return { response: 0 }; } };
  await ask(dlg, { isDestroyed: () => false, isVisible: () => false }, [JOB]);
  await ask(dlg, WIN, [JOB]);
  assert.deepStrictEqual(calls, [1, 2]);
});

test("runningJobs keeps the stoppable running jobs; an unreachable Studio never blocks quitting", async () => {
  const calls = [];
  const jobs = await runningJobs("http://s", fakeFetch([JOB, { id: "setup", status: "running", stoppable: false }], calls));
  assert.deepStrictEqual(jobs.map((j) => j.id), ["studio-a"]);
  assert.deepStrictEqual(await runningJobs("http://s", async () => { throw new Error("ECONNREFUSED"); }), []);
  assert.deepStrictEqual(await runningJobs("", fakeFetch([JOB], [])), []);
});

test("check(): nothing running → go on, no question", async () => {
  const seen = [];
  const g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(2, seen), getWin: () => WIN, fetchImpl: fakeFetch([], []) });
  assert.strictEqual(await g.check("quit"), true);
  assert.strictEqual(seen.length, 0);
});

test("check(): Keep working → stays; Hide → hides, stays; Stop → stops each job, then goes on", async () => {
  let calls = [], hidden = 0;
  let g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(0, []), getWin: () => WIN, fetchImpl: fakeFetch([JOB], calls), onHide: () => { hidden += 1; } });
  assert.strictEqual(await g.check(), false);
  assert.ok(!calls.some((c) => c[1] === "POST"));
  g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(1, []), getWin: () => WIN, fetchImpl: fakeFetch([JOB], calls), onHide: () => { hidden += 1; } });
  assert.strictEqual(await g.check(), false);
  assert.strictEqual(hidden, 1);
  calls = [];
  g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(3, []), getWin: () => WIN, fetchImpl: fakeFetch([JOB], calls) });
  assert.strictEqual(await g.check("quit"), true);
  const stop = calls.find((c) => c[1] === "POST");
  assert.strictEqual(stop[0], "http://s/live/run/studio-a/stop");
  // restart / server: no Hide button, so the third button is Stop
  calls = [];
  g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(2, []), getWin: () => WIN, fetchImpl: fakeFetch([JOB], calls) });
  assert.strictEqual(await g.check("server"), true);
  assert.ok(calls.some((c) => c[1] === "POST"));
});

test("a second quit while the question is open does not ask twice", async () => {
  let release, n = 0;
  const dlg = { showMessageBox: () => { n += 1; return new Promise((r) => { release = () => r({ response: 0 }); }); } };
  const g = new QuitGuard({ getBase: () => "http://s", dialog: dlg, getWin: () => WIN, fetchImpl: fakeFetch([JOB], []) });
  const a = g.check(), b = (async () => { await new Promise((r) => setTimeout(r, 20)); return g.check(); })();
  await new Promise((r) => setTimeout(r, 60));
  release();
  assert.deepStrictEqual(await Promise.all([a, b]), [false, false]);
  assert.strictEqual(n, 1);
});

test("stopJobs reports each job", async () => {
  const out = await stopJobs("http://s", [JOB], fakeFetch([JOB], []));
  assert.deepStrictEqual(out, [{ id: "studio-a", ok: true, status: "failed" }]);
  const bad = await stopJobs("http://s", [JOB], async () => { throw new Error("gone"); });
  assert.strictEqual(bad[0].ok, false);
});

test("main.js wires the guard into every way out, the tray, taskbar progress and notifications", () => {
  const main = fs.readFileSync(path.join(__dirname, "..", "main.js"), "utf8");
  const pre = fs.readFileSync(path.join(__dirname, "..", "preload.js"), "utf8");
  assert.match(main, /mainWin\.on\("close", \(e\) => \{[\s\S]*?guarded\("quit"/);
  assert.match(main, /app\.on\("before-quit", \(e\) => \{[\s\S]*?guarded\("quit"/);
  assert.match(main, /ipcMain\.handle\("kd:restart"[\s\S]*?quitGuard\.check\("restart", restartNow\)/);
  assert.match(main, /quitGuard\.check\(action, then\)/);  // every guarded way out can be queued "… when finished"
  assert.match(main, /quitGuard\.cancelPending\(\)/);
  assert.match(main, /guarded\("server", \(\) => openProject\(dir, Object\.assign\(\{\}, opts, \{ guarded: true \}\)\)\)/);
  // another project opens in place: the server (and every project's running export / upload) goes on
  assert.match(main, /\/live\/open-dir`/);
  assert.match(main, /openProject\(config\.project, \{ restart: true \}\)/);
  assert.match(main, /forceQuit = true; app\.quit\(\)/);  // signals never ask
  assert.match(main, /new Tray\(/);
  assert.match(main, /ipcMain\.handle\("kd:job-progress"[\s\S]*?updater\.showProgress\(mainWin, p\)/);
  assert.match(main, /ipcMain\.handle\("kd:notify"[\s\S]*?new Notification\(/);
  assert.match(pre, /jobProgress: \(p, text\) => ipcRenderer\.invoke\("kd:job-progress"/);
  assert.match(pre, /notify: \(title, body\) => ipcRenderer\.invoke\("kd:notify"/);
});

test("uploads in the background uploader (blocksQuit: false) never block a quit, restart or update", async () => {
  const bg = Object.assign({}, JOB, { id: "studio-bg", blocksQuit: false, background: true });
  assert.deepStrictEqual(await runningJobs("http://s", fakeFetch([bg], [])), []);
  const seen = [];
  const g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(0, seen), getWin: () => WIN, fetchImpl: fakeFetch([bg], []) });
  assert.strictEqual(await g.check("restart"), true);
  assert.strictEqual(seen.length, 0);
  // an export beside it still asks, and only names the export
  const ex = Object.assign({}, JOB, { id: "studio-ex", kind: "export", step: "Encode" });
  assert.deepStrictEqual((await runningJobs("http://s", fakeFetch([bg, ex], []))).map((j) => j.id), ["studio-ex"]);
});

test("“… when finished” queues the action and runs it by itself once the export ends", async () => {
  let running = [JOB];
  const fetchImpl = async (url) => ({ json: async () => ({ jobs: [], running }) });
  const deferred = [];
  const g = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(1, []), getWin: () => WIN, fetchImpl, pollMs: 10, onDefer: (p) => deferred.push(p.action) });
  let did = 0;
  assert.strictEqual(await g.check("restart", () => { did += 1; }), false);  // button 1 of restart = Restart when finished
  assert.deepStrictEqual(deferred, ["restart"]);
  assert.ok(g.pending && g.pending.action === "restart");
  await new Promise((r) => setTimeout(r, 60));
  assert.strictEqual(did, 0);  // the export still runs
  running = [];
  await new Promise((r) => setTimeout(r, 60));
  assert.strictEqual(did, 1);
  assert.strictEqual(g.pending, null);
  // cancelled: never runs
  running = [JOB];
  assert.strictEqual(await g.check("quit", () => { did += 1; }), false);  // quit: button 1 is Hide → not queued
  const g2 = new QuitGuard({ getBase: () => "http://s", dialog: fakeDialog(1, []), getWin: () => WIN, fetchImpl, pollMs: 10, canHide: () => false });
  assert.strictEqual(await g2.check("quit", () => { did += 1; }), false);
  assert.ok(g2.cancelPending());
  running = [];
  await new Promise((r) => setTimeout(r, 60));
  assert.strictEqual(did, 1);
});
