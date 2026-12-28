"use strict";
/* The Jobs window: auto-open on a new job, the close warning (Keep open · Hide to tray · Quit when finished · Stop and
   quit), stopping jobs, staying alive without the Studio window, and the inhibitor following the jobs (all mocked). */
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { JobsWatch, describeClose, askClose, stopAll, keepAlive, CLOSE_BUTTONS } = require("../lib/jobswindow");

const RUN = { id: "studio-a", state: "running", kind: "export", out: "ep3.mp4", title: "Export ep3", step: "Finish → MP4 · Re-render", stepNo: 1, stepsTotal: 2, pct: 45.2, background: true };
const UP = { id: "up-1", state: "queued", kind: "upload", out: "ep2.mp4", step: "Queued — #1", worker: true, queueKind: "upload", background: true };
const DONE = { id: "studio-d", state: "done", kind: "export", out: "old.mp4" };

test("the close warning names the jobs, their step and %; Keep open is the default", async () => {
  const d = describeClose([RUN, DONE]);
  assert.strictEqual(d.message, "An export is running: ep3.mp4 (step 1/2 · Finish → MP4 · Re-render · 45%).");
  assert.deepStrictEqual(d.buttons, ["Keep open", "Hide to tray (keeps working)", "Quit when finished", "Pause job(s) and quit"]);
  assert.match(d.detail, /background workers, so quitting the app does not stop them/);
  const two = describeClose([RUN, UP]);
  assert.match(two.message, /^2 exports \/ uploads are running\.$/);
  assert.match(two.detail, /• Upload ep2\.mp4: Queued — #1 · queued \(background worker\)/);
  for (const [resp, want] of [[0, "keep"], [1, "hide"], [2, "later"], [3, "stop"]]) {
    const seen = [];
    const dlg = { showMessageBox: async (a, b) => { seen.push(b || a); return { response: resp }; } };
    assert.strictEqual(await askClose(dlg, { isDestroyed: () => false, isVisible: () => true }, [RUN]), want);
    assert.strictEqual(seen[0].defaultId, 0); assert.strictEqual(seen[0].cancelId, 0);
  }
  assert.strictEqual(CLOSE_BUTTONS.length, 4);
});

test("Pause job(s): chain jobs pause through /live/queue, worker-only jobs pause through /live/bg", async () => {
  const calls = [];
  const f = async (url, init) => { calls.push([url, JSON.parse(init.body)]); return { json: async () => ({ ok: true }) }; };
  const r = await stopAll("http://s", [RUN, UP, DONE], f);
  assert.deepStrictEqual(r.map((x) => x.ok), [true, true]);
  assert.deepStrictEqual(calls, [["http://s/live/queue", { action: "pause", id: "studio-a", wait: 3 }],
    ["http://s/live/bg", { queue: "upload", action: "pause", id: "up-1" }]]);
});

test("Pause all / Resume all post one action; paused jobs are not active (no inhibitor, no close warning)", async () => {
  const { pauseAll, resumeAll, active, paused } = require("../lib/jobswindow");
  const calls = [];
  const f = async (url, init) => { calls.push([url, JSON.parse(init.body)]); return { json: async () => ({ ok: true }) }; };
  await pauseAll("http://s", f); await resumeAll("http://s", f);
  assert.deepStrictEqual(calls, [["http://s/live/queue", { action: "pause-all" }], ["http://s/live/queue", { action: "resume-all" }]]);
  const P = { id: "p", state: "paused", kind: "export", title: "Ep", pct: 40 };
  assert.deepStrictEqual(active([P]), []);
  assert.deepStrictEqual(paused([P, RUN]).map((j) => j.id), ["p"]);
  assert.strictEqual(describeClose([P, RUN]).message.includes("An export is running"), true);
});

test("a new job opens the Jobs window (inactive) once; the inhibitor follows; the countdown notifies once", async () => {
  let views = [{ jobs: [DONE] }, { jobs: [DONE, RUN] }, { jobs: [DONE, RUN] }, { jobs: [DONE, RUN, UP] },
    { jobs: [DONE], afterJobs: { countdown: { at: 100, started: 40, label: "Shut down" } } },
    { jobs: [DONE], afterJobs: { countdown: { at: 100, started: 40, label: "Shut down" } } }];
  const opened = [], reasons = [], notes = [];
  const w = new JobsWatch({
    getBase: () => "http://s", fetchImpl: async () => ({ json: async () => views.shift() }),
    inhibitor: { update: (r) => reasons.push(r), release: () => reasons.push("released") },
    openWindow: (o) => opened.push(o), onNotify: (cd) => notes.push(cd.label),
  });
  for (let i = 0; i < 6; i += 1) await w.poll();
  assert.deepStrictEqual(opened, [{ inactive: true }, { inactive: true }]);  // RUN appeared, then UP
  assert.deepStrictEqual(reasons, ["", "Exporting ep3.mp4 — 45%", "Exporting ep3.mp4 — 45%", "Exporting ep3.mp4 — 45% (and 1 more)", "", ""]);
  assert.deepStrictEqual(notes, ["Shut down"]);
  assert.strictEqual(w.busy, false);
  // the server restarts: the last view (and the lock) is kept until it answers again
  const w2 = new JobsWatch({ getBase: () => "http://s", fetchImpl: async () => { throw new Error("ECONNREFUSED"); } });
  w2.apply({ jobs: [RUN] });
  await w2.poll();
  assert.strictEqual(w2.busy, true);
  assert.strictEqual(w2.ok, false);
});

test("a view nobody confirms (server gone / hung) lets the shutdown lock go after staleMs", async () => {
  let t = 0;
  const reasons = [];
  let base = "http://s";
  const w = new JobsWatch({ getBase: () => base, fetchImpl: async () => { throw new Error("ECONNREFUSED"); }, now: () => t, staleMs: 20000,
    inhibitor: { update: (r) => reasons.push(r), release: () => {} } });
  w.apply({ jobs: [RUN] });
  t += 5000; await w.poll();
  assert.deepStrictEqual(reasons, ["Exporting ep3.mp4 — 45%"]);   // a short restart keeps it
  base = ""; t += 20000; await w.poll();
  assert.deepStrictEqual(reasons, ["Exporting ep3.mp4 — 45%", ""]);
});

test("the app stays alive without the Studio window while the Jobs window is open or a job runs", () => {
  assert.strictEqual(keepAlive({ jobsWinOpen: false, busy: false }), false);
  assert.strictEqual(keepAlive({ jobsWinOpen: true, busy: false }), true);
  assert.strictEqual(keepAlive({ jobsWinOpen: false, busy: true }), true);
  assert.strictEqual(keepAlive({ jobsWinOpen: true, busy: true, quitting: true }), false);
});

test("main.js wires it: own window + preload, close warning, session end never refused, tray, menu, Ctrl+J", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "main.js"), "utf8");
  assert.match(src, /title: "Exports & Uploads — Khordegir Studio"/);
  assert.match(src, /preload-jobs\.js/);
  assert.match(src, /jobsWin\.on\("close"[\s\S]*?closeWarning\("close"\)/);
  assert.doesNotMatch(src, /query-session-end[^\n]*preventDefault/);
  assert.match(src, /attachSessionEnd\(jobsWin, sessionEndQuit/);
  assert.match(src, /label: "Release shutdown block"/);
  assert.match(src, /if \(jobsWatch\.busy\) \{ closeWarning\("quit"\); return; \}/);
  assert.match(src, /accelerator: "CmdOrCtrl\+J"/);
  assert.match(src, /When all jobs finish/);
  assert.match(src, /window-all-closed", \(\) => \{ if \(keepAlive/);
  const pre = fs.readFileSync(path.join(__dirname, "..", "preload-jobs.js"), "utf8");
  assert.match(pre, /exposeInMainWorld\("khordegirJobs"/);
});
