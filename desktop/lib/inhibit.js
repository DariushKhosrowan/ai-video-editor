"use strict";
/* Keep the computer from shutting down / sleeping while an export or upload runs, and let it go when none does.

   * every OS: powerSaveBlocker 'prevent-app-suspension' (no idle sleep)
   * Linux: a logind inhibitor lock held by `systemd-inhibit --what=shutdown:sleep:idle --who="Khordegir Studio"
     --why="Exporting X — 45%" --mode=block sleep infinity` for as long as the child lives; when block is not
     permitted (polkit) it falls back to --mode=delay. The reason is refreshed (a new lock taken before the old one is
     let go) when it changes, at most every 30 s.
   * Windows: ShutdownBlockReasonCreate(hwnd, reason) through koffi when that optional module is installed, and the
     window's 'query-session-end' is refused (main.js), so Windows lists "Khordegir Studio is preventing shutdown"
   * macOS: the quit is cancelled in before-quit (main.js) while busy, which cancels a logout / shutdown.
   An OS can still force a shutdown (a forced power-off, `shutdown -f`, an admin policy, a flat battery): the jobs are
   resumable and the background workers continue them on the next start. */
const { spawn } = require("child_process");

class Inhibitor {
  constructor({ blocker, platform = process.platform, spawnImpl = spawn, log = () => {}, now = () => Date.now(), winBlock = null, refreshMs = 30000 } = {}) {
    Object.assign(this, { blocker, platform, spawnImpl, log, now, winBlock, refreshMs });
    this.saverId = null;
    this.child = null;
    this.mode = "block";
    this.reason = "";
    this.since = 0;
    this.lastSpawn = 0;
  }

  get held() { return this.saverId != null || !!this.child || !!this.winHeld; }

  /** Busy with ``reason`` ("Exporting x.mp4 — 45%"), or idle (empty / null): acquire, refresh or release. */
  update(reason) {
    if (!reason) return this.release();
    if (this.saverId == null && this.blocker) {
      try { this.saverId = this.blocker.start("prevent-app-suspension"); } catch (e) { this.log(`inhibit: power save blocker: ${e.message}`); }
    }
    if (this.platform === "linux") this._linux(reason);
    if (this.platform === "win32" && this.winBlock) {
      try { this.winHeld = this.winBlock.create(reason) !== false; } catch (e) { this.log(`inhibit: ShutdownBlockReasonCreate: ${e.message}`); }
    }
    if (!this.since) { this.since = this.now(); this.log(`inhibit: on — ${reason}`); }
    this.reason = reason;
    return true;
  }

  _linux(reason) {
    const due = !this.child || (reason !== this.reason && this.now() - this.lastSpawn >= this.refreshMs);
    if (!due) return;
    const old = this.child;
    this.child = this._spawn(reason, this.mode);
    if (old) this._kill(old);
  }

  _spawn(reason, mode) {
    this.lastSpawn = this.now();
    let c;
    try {
      c = this.spawnImpl("systemd-inhibit", ["--what=shutdown:sleep:idle", "--who=Khordegir Studio", `--why=${reason}`, `--mode=${mode}`, "sleep", "infinity"],
        { stdio: "ignore", detached: false });
    } catch (e) { this.log(`inhibit: systemd-inhibit: ${e.message}`); return null; }
    const started = this.now();
    c.on("error", (e) => { this.log(`inhibit: systemd-inhibit unavailable (${e.message})`); if (this.child === c) this.child = null; });
    c.on("exit", (code) => {
      if (this.child !== c) return;
      this.child = null;
      // refused at once (polkit does not allow "block" here): take a delay lock instead
      if (this.mode === "block" && this.now() - started < 3000 && code !== null && this.reason) {
        this.mode = "delay";
        this.log("inhibit: block lock not permitted — holding a delay lock instead");
        this.child = this._spawn(this.reason, "delay");
      }
    });
    return c;
  }

  _kill(c) { try { c.kill("SIGTERM"); } catch (_) {} }

  release() {
    const was = this.held;
    if (this.saverId != null && this.blocker) { try { this.blocker.stop(this.saverId); } catch (_) {} }
    this.saverId = null;
    const c = this.child; this.child = null;
    if (c) this._kill(c);
    if (this.winHeld && this.winBlock) { try { this.winBlock.destroy(); } catch (_) {} }
    this.winHeld = false;
    if (was) this.log(`inhibit: off (held ${Math.round((this.now() - this.since) / 1000)} s)`);
    this.since = 0; this.reason = "";
    return false;
  }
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

module.exports = { Inhibitor, windowsShutdownBlock, reasonFor };
