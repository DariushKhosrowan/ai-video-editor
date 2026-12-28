"use strict";
/* Keep the computer from sleeping while an export or upload runs, never stop the user from shutting down, and hold
   NOTHING once no job is active.

   Holds are reference counted: every running job (or code path) takes one with acquire() / hold(), and gives it back
   in a finally, so success, an error and a cancel all release it. The OS-level locks exist exactly while the count
   is above zero:

   * every OS: powerSaveBlocker 'prevent-app-suspension' (no idle sleep).
   * Linux: ONE logind DELAY lock (never "block": a block lock makes `poweroff` fail with "Operation inhibited by
     Khordegir Studio"), held by
       systemd-inhibit --what=shutdown:sleep --who="Khordegir Studio" --why="Uploading x — 45%" --mode=delay \
         sh -c '<watchdog: exits when the app's PID is gone>' khordegir-inhibit <app pid>
     A delay lock only lets the app save its state for a few seconds (logind InhibitDelayMaxSec, 5 s by default), then
     the poweroff goes on. The child runs in its own process group, is killed SIGTERM then SIGKILL, and its watchdog
     ends it when the app dies (a crash, kill -9), so no inhibitor outlives the app. A new reason replaces the process:
     the new lock is taken first, then the old one is killed; there is never more than one live lock.
     While held, `gdbus monitor` listens for logind's PrepareForShutdown (→ onPrepareForShutdown: save, kill children,
     exit) and PrepareForSleep (the lock is let go for the sleep and taken again on wake).
     cleanupStale() kills inhibitors left over by an earlier run (this user's, --who="Khordegir Studio").
   * Windows: ShutdownBlockReasonCreate(hwnd, reason) through koffi when that optional module is installed — only a
     label while a job truly runs; the app never refuses the session end (main.js quits promptly on 'session-end').
   * macOS: the blocker only; powerMonitor 'shutdown' lets a logout / shutdown quit the app (main.js).
   Jobs are resumable: background workers continue them on the next start. */
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

const WHO = "Khordegir Studio";
const WATCHDOG_TAG = "khordegir-inhibit";
const MONITOR_TAG = "khordegir-logind-watch";
// exits (releasing the lock) as soon as the app's PID ($1) is gone
const WATCHDOG = 'while kill -0 "$1" 2>/dev/null; do sleep 2; done';
// logind's signals on stdout; ends with the app ($1) too
const MONITOR = 'gdbus monitor --system --dest org.freedesktop.login1 --object-path /org/freedesktop/login1 & m=$!; '
  + 'trap \'kill $m 2>/dev/null\' EXIT INT TERM; while kill -0 "$1" 2>/dev/null && kill -0 "$m" 2>/dev/null; do sleep 2; done';

function defaultKill(c, sig) {
  // the whole process group (systemd-inhibit + its watchdog), else the child itself
  if (c && c.pid) { try { process.kill(-c.pid, sig); return; } catch (_) {} }
  try { c.kill(sig); } catch (_) {}
}

class Inhibitor {
  constructor({ blocker, platform = process.platform, spawnImpl = spawn, log = () => {}, now = () => Date.now(), winBlock = null,
    refreshMs = 30000, killGraceMs = 2000, parentPid = process.pid, killImpl = defaultKill, setTimer = setTimeout,
    clearTimer = clearTimeout, monitor = true, onPrepareForShutdown = null } = {}) {
    Object.assign(this, { blocker, platform, spawnImpl, log, now, winBlock, refreshMs, killGraceMs, parentPid, killImpl,
      setTimer, clearTimer, monitor, onPrepareForShutdown });
    this.holds = new Map();      // id → reason (refcount = size)
    this.nextId = 1;
    this.jobsHold = null;        // the hold update() keeps for the Jobs window's view
    this.saverId = null;
    this.child = null;           // the ONE live systemd-inhibit
    this.kids = new Set();       // every inhibitor / monitor child not yet exited (killed ones until they are gone)
    this.mon = null;
    this.winHeld = false;
    this.reason = "";
    this.since = 0;
    this.lastSpawn = 0;
    this.suspended = false;      // "Release shutdown block": nothing held until the jobs go idle
    this.sleeping = false;       // PrepareForSleep(true) … (false)
  }

  get count() { return this.holds.size; }
  get held() { return this.saverId != null || !!this.child || !!this.winHeld; }
  /** Live inhibitor processes (for tests / Diagnostics). */
  get live() { return [...this.kids].filter((c) => c.__role === "inhibit"); }

  /** Take a hold; returns a handle whose release() is idempotent. */
  acquire(reason) {
    const id = this.nextId++;
    this.holds.set(id, String(reason || "Working"));
    this._sync();
    let done = false;
    return {
      id,
      update: (r) => { if (!done && r) { this.holds.set(id, String(r)); this._sync(); } },
      release: () => { if (done) return; done = true; this.holds.delete(id); this._sync(); },
    };
  }

  /** Run ``fn`` with a hold, released however it ends (success, throw, cancel/abort). */
  async hold(reason, fn) {
    const h = this.acquire(reason);
    try { return await fn(h); } finally { h.release(); }
  }

  /** The Jobs window's view: busy with ``reason`` ("Exporting x.mp4 — 45%"), or idle (empty / null). */
  update(reason) {
    if (!reason) {
      if (this.jobsHold) { const h = this.jobsHold; this.jobsHold = null; h.release(); }
      if (!this.count && this.suspended) { this.suspended = false; this.log("inhibit: jobs idle — automatic blocking back on"); }
      this._sync();
      return false;
    }
    if (this.jobsHold) this.jobsHold.update(reason); else this.jobsHold = this.acquire(reason);
    return !this.suspended;
  }

  /** Let everything go (app quit, Jobs watch stopped). */
  release() {
    this.holds.clear();
    this.jobsHold = null;
    this._sync();
    return false;
  }

  /** The menu's "Release shutdown block": drop every lock now (also stale ones) and stay off until the jobs go idle. */
  forceRelease() {
    this.suspended = true;
    this._sync();
    let stale = [];
    if (this.platform === "linux") { try { stale = cleanupStale({ selfPid: this.parentPid, log: this.log }); } catch (e) { this.log(`inhibit: cleanup: ${e.message}`); } }
    this.log("inhibit: released by the user");
    return { ok: true, stale: stale.length };
  }

  _currentReason() {
    if (this.jobsHold && this.holds.has(this.jobsHold.id)) return this.holds.get(this.jobsHold.id);
    let r = ""; for (const v of this.holds.values()) r = v;
    return r;
  }

  _sync() {
    const want = this.count > 0 && !this.suspended;
    if (!want) return this._teardown();
    const reason = this._currentReason();
    if (this.saverId == null && this.blocker) {
      try { this.saverId = this.blocker.start("prevent-app-suspension"); } catch (e) { this.log(`inhibit: power save blocker: ${e.message}`); }
    }
    if (this.platform === "linux") { if (!this.sleeping) this._linux(reason); this._startMonitor(); }
    if (this.platform === "win32" && this.winBlock) {
      try { if (!this.winHeld || reason !== this.reason) this.winHeld = this.winBlock.create(reason) !== false; } catch (e) { this.log(`inhibit: ShutdownBlockReasonCreate: ${e.message}`); }
    }
    if (!this.since) { this.since = this.now(); this.log(`inhibit: on — ${reason}`); }
    this.reason = reason;
  }

  _teardown() {
    const was = this.held;
    if (this.saverId != null && this.blocker) { try { this.blocker.stop(this.saverId); } catch (_) {} }
    this.saverId = null;
    const c = this.child; this.child = null;
    if (c) this._kill(c);
    this._stopMonitor();
    if (this.winHeld && this.winBlock) { try { this.winBlock.destroy(); } catch (_) {} }
    this.winHeld = false;
    if (was) this.log(`inhibit: off (held ${Math.round((this.now() - this.since) / 1000)} s)`);
    this.since = 0; this.reason = "";
  }

  _linux(reason) {
    const due = !this.child || (reason !== this.child.__reason && this.now() - this.lastSpawn >= this.refreshMs);
    if (!due) return;
    const old = this.child;
    this.child = this._spawn(reason);   // the new lock first …
    if (old) this._kill(old);           // … then the old one goes
  }

  _spawn(reason) {
    this.lastSpawn = this.now();
    let c;
    try {
      c = this.spawnImpl("systemd-inhibit", ["--what=shutdown:sleep", `--who=${WHO}`, `--why=${reason}`, "--mode=delay",
        "sh", "-c", WATCHDOG, WATCHDOG_TAG, String(this.parentPid)], { stdio: "ignore", detached: true });
    } catch (e) { this.log(`inhibit: systemd-inhibit: ${e.message}`); return null; }
    c.__role = "inhibit";
    c.__reason = reason;
    this._track(c);
    c.on("error", (e) => { this.log(`inhibit: systemd-inhibit unavailable (${e.message})`); this._gone(c); if (this.child === c) this.child = null; });
    return c;
  }

  _track(c) {
    this.kids.add(c);
    c.on("exit", () => this._gone(c));
  }

  _gone(c) {
    this.kids.delete(c);
    if (c.__killTimer) { this.clearTimer(c.__killTimer); c.__killTimer = null; }
    if (this.child === c) this.child = null;
    if (this.mon === c) this.mon = null;
  }

  _kill(c) {
    if (c.__killing) return;
    c.__killing = true;
    this.killImpl(c, "SIGTERM");
    if (!this.kids.has(c)) return;
    const t = this.setTimer(() => { c.__killTimer = null; if (this.kids.has(c)) this.killImpl(c, "SIGKILL"); }, this.killGraceMs);
    if (t && t.unref) t.unref();
    c.__killTimer = t;
  }

  /** Kill every child now (process 'exit': synchronous, no timers left). */
  killAllNow() {
    this.holds.clear(); this.jobsHold = null;
    this._teardown();
    for (const c of [...this.kids]) this.killImpl(c, "SIGKILL");
  }

  _startMonitor() {
    if (!this.monitor || this.mon) return;
    let m;
    try { m = this.spawnImpl("sh", ["-c", MONITOR, MONITOR_TAG, String(this.parentPid)], { stdio: ["ignore", "pipe", "ignore"], detached: true }); }
    catch (e) { this.log(`inhibit: logind monitor: ${e.message}`); return; }
    m.__role = "monitor";
    this.mon = m;
    this._track(m);
    m.on("error", () => this._gone(m));
    let buf = "";
    if (m.stdout) m.stdout.on("data", (d) => {
      buf += String(d);
      const lines = buf.split("\n"); buf = lines.pop();
      for (const l of lines) this.onLogindLine(l);
    });
  }

  _stopMonitor() { const m = this.mon; this.mon = null; if (m) this._kill(m); }

  /** One line of `gdbus monitor` output. */
  onLogindLine(line) {
    if (/PrepareForShutdown \(true/.test(line)) {
      this.log("inhibit: logind PrepareForShutdown — saving and quitting");
      try { if (this.onPrepareForShutdown) this.onPrepareForShutdown(); } catch (e) { this.log(`inhibit: on shutdown: ${e.message}`); }
    } else if (/PrepareForSleep \(true/.test(line)) {
      // going to sleep: let the delay lock go at once so the sleep is not held up; taken again on wake
      this.sleeping = true;
      const c = this.child; this.child = null; if (c) this._kill(c);
    } else if (/PrepareForSleep \(false/.test(line)) {
      this.sleeping = false;
      this._sync();
    }
  }
}

/** Linux: kill inhibitors an earlier run left (this user's, --who="Khordegir Studio", not this process's own), and
    their watchdog / `sleep infinity` children. Returns the PIDs killed. */
function cleanupStale({ procRoot = "/proc", uid = typeof process.getuid === "function" ? process.getuid() : -1, selfPid = process.pid,
  fsImpl = fs, kill = (pid, sig) => process.kill(pid, sig), log = () => {}, setTimer = setTimeout } = {}) {
  const procs = [];
  let names = [];
  try { names = fsImpl.readdirSync(procRoot); } catch (_) { return []; }
  for (const n of names) {
    if (!/^\d+$/.test(n)) continue;
    try {
      const argv = fsImpl.readFileSync(path.join(procRoot, n, "cmdline"), "utf8").split("\0");
      if (argv.length && argv[argv.length - 1] === "") argv.pop();
      const status = fsImpl.readFileSync(path.join(procRoot, n, "status"), "utf8");
      const u = Number((/^Uid:\s*(\d+)/m.exec(status) || [])[1]);
      const ppid = Number((/^PPid:\s*(\d+)/m.exec(status) || [])[1]);
      procs.push({ pid: Number(n), argv, uid: u, ppid });
    } catch (_) { /* gone, or not ours to read */ }
  }
  const mine = procs.filter((p) => p.uid === uid && p.pid !== selfPid);
  const isOurInhibit = (p) => path.basename(p.argv[0] || "") === "systemd-inhibit" && p.argv.includes(`--who=${WHO}`) && p.ppid !== selfPid;
  const stale = mine.filter(isOurInhibit);
  const ids = new Set(stale.map((p) => p.pid));
  const helpers = mine.filter((p) => p.ppid !== selfPid && ((ids.has(p.ppid) && (p.argv.includes(WATCHDOG_TAG) || (p.argv[0] || "").endsWith("sleep")))
    || (p.argv.includes(MONITOR_TAG) && !p.argv.includes(String(selfPid)))));
  const victims = [...stale, ...helpers].map((p) => p.pid);
  for (const pid of victims) { try { kill(pid, "SIGTERM"); } catch (_) {} }
  if (victims.length) {
    log(`inhibit: killed ${stale.length} stale inhibitor(s) from an earlier run (${victims.join(", ")})`);
    const t = setTimer(() => { for (const pid of victims) { try { kill(pid, 0); kill(pid, "SIGKILL"); } catch (_) {} } }, 2000);
    if (t && t.unref) t.unref();
  }
  return victims;
}

/** Windows: ShutdownBlockReasonCreate / Destroy on the window's HWND via koffi (optional; null when not installed). */
function windowsShutdownBlock(getWin, requireImpl = require) {
  let koffi;
  try { koffi = requireImpl("koffi"); } catch (_) { return null; }
  const user32 = koffi.load("user32.dll");
  const create = user32.func("bool __stdcall ShutdownBlockReasonCreate(void *hWnd, str16 reason)");
  const destroy = user32.func("bool __stdcall ShutdownBlockReasonDestroy(void *hWnd)");
  const hwnd = () => { const w = getWin(); if (!w || w.isDestroyed()) return null; const b = w.getNativeWindowHandle(); return b.length >= 8 ? b.readBigUInt64LE(0) : BigInt(b.readUInt32LE(0)); };
  return {
    create: (reason) => { const h = hwnd(); return h ? create(koffi.as(h, "void *"), reason) : false; },
    destroy: () => { const h = hwnd(); return h ? destroy(koffi.as(h, "void *")) : false; },
  };
}

/** The reason line for the running jobs: "Exporting monastery.mp4 — 45%" (+ "and 2 more"). */
function reasonFor(jobs) {
  const act = (jobs || []).filter((j) => j && (j.state === "running" || j.state === "queued"));
  if (!act.length) return "";
  const r = act.find((j) => j.state === "running") || act[0];
  const verb = r.kind === "upload" ? "Uploading" : "Exporting";
  const pct = r.state === "running" && typeof r.pct === "number" ? ` — ${Math.floor(r.pct)}%` : " — queued";
  return `${verb} ${r.out || r.title || "a job"}${pct}${act.length > 1 ? ` (and ${act.length - 1} more)` : ""}`;
}

module.exports = { Inhibitor, cleanupStale, windowsShutdownBlock, reasonFor, WHO, WATCHDOG, MONITOR };
