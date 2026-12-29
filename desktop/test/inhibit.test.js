"use strict";
/* The shutdown / sleep inhibitor: refcounted holds, ONE logind delay lock (never block), replaced on a new reason,
   killed SIGTERM → SIGKILL, gone when the job ends / errors / is cancelled / the app dies (spawn mocked), stale locks of
   an earlier run cleaned up, and the watchdog really exits when its parent dies (real processes). */
const test = require("node:test");
const assert = require("node:assert");
const { EventEmitter } = require("node:events");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { Inhibitor, cleanupStale, reasonFor, windowsShutdownBlock, WATCHDOG } = require("../lib/inhibit");

let nextPid = 1000;
function fakes({ ignoreTerm = false } = {}) {
  const calls = { start: [], stop: [], spawn: [], kill: [] };
  const blocker = { start: (t) => { calls.start.push(t); return 7; }, stop: (id) => calls.stop.push(id) };
  const kids = [];
  const timers = [];
  const spawnImpl = (cmd, args, opts) => {
    const c = new EventEmitter();
    c.pid = nextPid++; c.alive = true; c.cmd = cmd; c.args = args; c.opts = opts;
    c.stdout = cmd === "sh" ? new EventEmitter() : null;
    kids.push(c); calls.spawn.push([cmd, args]);
    return c;
  };
  // the process (group) dies on SIGTERM, unless told to ignore it; always on SIGKILL
  const killImpl = (c, sig) => {
    calls.kill.push([c.pid, sig]);
    if (!c.alive) return;
    if (sig === "SIGKILL" || !ignoreTerm) { c.alive = false; c.emit("exit", null, sig); }
  };
  const setTimer = (fn, ms) => { const t = { fn, ms, done: false }; timers.push(t); return t; };
  const clearTimer = (t) => { if (t) t.done = true; };
  const runTimers = () => { for (const t of timers.splice(0)) if (!t.done) { t.done = true; t.fn(); } };
  let t = 0;
  const live = () => kids.filter((c) => c.alive && c.cmd === "systemd-inhibit");
  const opts = (o = {}) => Object.assign({ blocker, platform: "linux", spawnImpl, killImpl, setTimer, clearTimer, now: () => t, parentPid: 4242, monitor: false }, o);
  return { calls, blocker, spawnImpl, killImpl, kids, live, runTimers, opts, tick: (ms) => { t += ms; } };
}

test("reasonFor names the running job, its % and the rest", () => {
  assert.strictEqual(reasonFor([]), "");
  assert.strictEqual(reasonFor([{ state: "done", out: "a.mp4" }]), "");
  assert.strictEqual(reasonFor([{ state: "running", kind: "export", out: "ep3.mp4", pct: 45.6 }]), "Exporting ep3.mp4 — 45%");
  assert.strictEqual(reasonFor([{ state: "queued", kind: "export", title: "E" }, { state: "running", kind: "upload", out: "ep2.mp4", pct: 3 }]),
    "Uploading ep2.mp4 — 3% (and 1 more)");
});

test("Linux: a DELAY lock (never block) tied to the app's PID, in its own process group", () => {
  const f = fakes();
  const inh = new Inhibitor(f.opts());
  inh.update("Uploading a.mp4 — 1%");
  assert.deepStrictEqual(f.calls.start, ["prevent-app-suspension"]);
  const [cmd, args] = f.calls.spawn[0];
  assert.strictEqual(cmd, "systemd-inhibit");
  assert.deepStrictEqual(args, ["--what=shutdown:sleep", "--who=Khordegir Studio", "--why=Uploading a.mp4 — 1%", "--mode=delay",
    "sh", "-c", WATCHDOG, "khordegir-inhibit", "4242"]);
  assert.ok(!args.includes("--mode=block"));
  assert.strictEqual(f.kids[0].opts.detached, true);
  inh.release();
  assert.strictEqual(f.live().length, 0);
});

test("start → progress updates → finish: one lock at a time, replaced new-first, none left", () => {
  const f = fakes();
  const inh = new Inhibitor(f.opts());
  inh.update("Uploading take.mp4 — 1%");
  for (let p = 2; p <= 82; p += 1) { f.tick(1000); inh.update(`Uploading take.mp4 — ${p}%`); assert.ok(f.live().length <= 1, `at ${p}%`); }
  const spawned = f.calls.spawn.length;
  assert.ok(spawned >= 3 && spawned <= 4, `refreshed every 30 s, not per update (${spawned})`);
  // each replacement: the new process was spawned before the old one got its SIGTERM
  const order = [];
  const g = fakes();
  const inh2 = new Inhibitor(g.opts({ spawnImpl: (...a) => { order.push("spawn"); return g.spawnImpl(...a); }, killImpl: (c, s) => { order.push(`kill ${s}`); g.killImpl(c, s); } }));
  inh2.update("x — 1%"); g.tick(31000); inh2.update("x — 50%");
  assert.deepStrictEqual(order, ["spawn", "spawn", "kill SIGTERM"]);
  inh2.update("");
  assert.strictEqual(g.live().length, 0);
  // the upload finishes
  inh.update("");
  assert.strictEqual(f.live().length, 0);
  assert.strictEqual(inh.held, false);
  assert.deepStrictEqual(f.calls.stop, [7]);
  assert.strictEqual(inh.kids.size, 0);
});

test("refcount: released on success, on error and on cancel; the lock only goes with the last hold", async () => {
  const f = fakes();
  const inh = new Inhibitor(f.opts());
  await inh.hold("Exporting ok — 1%", async () => { assert.strictEqual(f.live().length, 1); return 1; });
  assert.strictEqual(f.live().length, 0);
  await assert.rejects(inh.hold("Exporting err — 1%", async () => { throw new Error("ffmpeg died"); }), /ffmpeg died/);
  assert.strictEqual(f.live().length, 0);
  const ac = new AbortController();
  const p = inh.hold("Uploading c — 1%", (h) => new Promise((_, rej) => ac.signal.addEventListener("abort", () => rej(new Error("cancelled")))));
  assert.strictEqual(f.live().length, 1);
  ac.abort();
  await assert.rejects(p, /cancelled/);
  assert.strictEqual(f.live().length, 0);
  assert.strictEqual(inh.count, 0);
  assert.strictEqual(inh.held, false);
  // two holds: one lock; it goes with the second release; a double release changes nothing
  const a = inh.acquire("A"), b = inh.acquire("B");
  assert.strictEqual(f.live().length, 1);
  a.release(); a.release();
  assert.strictEqual(f.live().length, 1);
  b.release();
  assert.strictEqual(f.live().length, 0);
  assert.strictEqual(f.calls.start.length, f.calls.stop.length);
});

test("a process that ignores SIGTERM gets SIGKILL", () => {
  const f = fakes({ ignoreTerm: true });
  const inh = new Inhibitor(f.opts());
  inh.update("Uploading z — 5%");
  inh.update("");
  assert.strictEqual(f.live().length, 1);   // still there after SIGTERM …
  f.runTimers();
  assert.strictEqual(f.live().length, 0);   // … SIGKILL
  assert.deepStrictEqual(f.calls.kill.map((k) => k[1]), ["SIGTERM", "SIGKILL"]);
});

test("the app dies (error / kill of the parent): killAllNow leaves no inhibitor; the monitor goes too", () => {
  const f = fakes({ ignoreTerm: true });
  const inh = new Inhibitor(f.opts({ monitor: true }));
  inh.update("Uploading y — 10%");
  assert.strictEqual(f.kids.filter((c) => c.alive).length, 2);   // lock + logind monitor
  inh.killAllNow();
  assert.strictEqual(f.kids.filter((c) => c.alive).length, 0);
});

test("logind PrepareForShutdown → the app's save-and-quit; PrepareForSleep lets the lock go and retakes it", () => {
  const f = fakes();
  let shut = 0;
  const inh = new Inhibitor(f.opts({ monitor: true, onPrepareForShutdown: () => { shut += 1; } }));
  inh.update("Uploading s — 40%");
  const mon = f.kids.find((c) => c.cmd === "sh");
  assert.ok(mon && /gdbus monitor --system/.test(mon.args[1]));
  mon.stdout.emit("data", "/org/freedesktop/login1: org.freedesktop.login1.Manager.PrepareForSleep (true,)\n");
  assert.strictEqual(f.live().length, 0);
  mon.stdout.emit("data", "/org/freedesktop/login1: org.freedesktop.login1.Manager.PrepareForSleep (false,)\n");
  assert.strictEqual(f.live().length, 1);
  mon.stdout.emit("data", "/org/freedesktop/login1: org.freedesktop.login1.Manager.PrepareFor");
  mon.stdout.emit("data", "Shutdown (true,)\n");
  assert.strictEqual(shut, 1);
  inh.release();
  assert.strictEqual(f.kids.filter((c) => c.alive).length, 0);
});

test("Release shutdown block: everything let go and kept off until the jobs go idle", () => {
  const f = fakes();
  const inh = new Inhibitor(f.opts({ platform: "darwin" }));
  inh.update("Exporting q — 3%");
  assert.strictEqual(inh.held, true);
  inh.forceRelease();
  assert.strictEqual(inh.held, false);
  inh.update("Exporting q — 4%");
  assert.strictEqual(inh.held, false);
  inh.update("");
  inh.update("Exporting r — 1%");
  assert.strictEqual(inh.held, true);
  inh.release();
});

test("cleanupStale kills this user's leftover Khordegir inhibitors (+ helpers), nobody else's", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "proc-"));
  const mk = (pid, argv, uid, ppid) => {
    fs.mkdirSync(path.join(root, String(pid)));
    fs.writeFileSync(path.join(root, String(pid), "cmdline"), argv.join("\0") + "\0");
    fs.writeFileSync(path.join(root, String(pid), "status"), `Name:\tx\nPPid:\t${ppid}\nUid:\t${uid}\t${uid}\t${uid}\t${uid}\n`);
  };
  mk(81079, ["systemd-inhibit", "--what=shutdown:sleep:idle", "--who=Khordegir Studio", "--why=Uploading take — 82%", "--mode=block", "sleep", "infinity"], 1000, 1);
  mk(81080, ["sleep", "infinity"], 1000, 81079);
  mk(81090, ["/usr/bin/systemd-inhibit", "--who=Khordegir Studio", "--mode=delay", "sh", "-c", WATCHDOG, "khordegir-inhibit", "777"], 1000, 1);
  mk(81091, ["sh", "-c", WATCHDOG, "khordegir-inhibit", "777"], 1000, 81090);
  mk(90000, ["systemd-inhibit", "--who=Khordegir Studio", "sleep", "infinity"], 1001, 1);   // another user
  mk(90001, ["systemd-inhibit", "--who=GNOME", "sleep", "infinity"], 1000, 1);              // another app
  mk(90002, ["systemd-inhibit", "--who=Khordegir Studio", "--mode=delay", "sh"], 1000, 5555); // this run's own
  mk(90003, ["sleep", "infinity"], 1000, 1234);                                              // unrelated sleep
  const killed = [];
  const out = cleanupStale({ procRoot: root, uid: 1000, selfPid: 5555, kill: (pid, sig) => killed.push([pid, sig]), setTimer: () => null });
  assert.deepStrictEqual(out.sort(), [81079, 81080, 81090, 81091]);
  assert.ok(killed.every(([, s]) => s === "SIGTERM"));
  fs.rmSync(root, { recursive: true, force: true });
});

test("Windows: a block reason only while a job runs, destroyed on release; macOS: only the blocker", () => {
  const f = fakes();
  const seen = [];
  const winBlock = { create: (r) => { seen.push(["create", r]); return true; }, destroy: () => seen.push(["destroy"]) };
  const inh = new Inhibitor(f.opts({ platform: "win32", winBlock }));
  inh.update("Exporting c.mp4 — 45%");
  inh.update("");
  assert.deepStrictEqual(seen, [["create", "Exporting c.mp4 — 45%"], ["destroy"]]);
  assert.strictEqual(f.calls.spawn.length, 0);
  assert.strictEqual(inh.held, false);
  const g = fakes();
  const mac = new Inhibitor(g.opts({ platform: "darwin" }));
  mac.update("Exporting d — 1%");
  assert.strictEqual(g.calls.spawn.length, 0);
  assert.strictEqual(mac.held, true);
  mac.release();
  assert.deepStrictEqual(g.calls.stop, [7]);
  assert.strictEqual(windowsShutdownBlock(() => null, () => { throw new Error("no koffi"); }), null);
});

test("the watchdog really exits when the process it watches dies (real processes, no systemd needed)", { skip: process.platform === "win32" }, async () => {
  const parent = spawn("sleep", ["30"], { stdio: "ignore" });
  const dog = spawn("sh", ["-c", WATCHDOG, "khordegir-inhibit", String(parent.pid)], { stdio: "ignore" });
  const exited = new Promise((res) => dog.on("exit", () => res(true)));
  await new Promise((r) => setTimeout(r, 300));
  assert.strictEqual(dog.exitCode, null);   // alive while the parent is
  parent.kill("SIGKILL");
  const ok = await Promise.race([exited, new Promise((r) => setTimeout(() => r(false), 6000))]);
  if (!ok) dog.kill("SIGKILL");
  assert.strictEqual(ok, true);
});
