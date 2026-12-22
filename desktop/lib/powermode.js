"use strict";
/* Upload-only mode, the desktop side (View → Upload-only mode in the Studio page → window.khordegirDesktop.powerMode).

   The page pauses itself (stage + thumbnail unloaded, devices released, slow job polling). The app then:
     • lets Chromium throttle the window (backgroundThrottling is off for recording; on again while the mode is on),
     • parks the off-screen recording stage (its 1920×1080 renderer is destroyed — no GPU / CPU until it is needed),
     • keeps the computer from suspending (powerSaveBlocker 'prevent-app-suspension') ONLY while a job runs —
       checked every 20 s from the Studio server (GET /live/jobs → running[]); no job, no blocker,
     • on Resume app (or a reload / another page in the window) undoes all of it and warms the recording stage again
       for the project that is open, so Record starts instantly as before.
   Uploads already run at a low CPU priority (the Studio server renices every upload-lane process, live.py run_cmd).

   Pure of Electron: everything it touches is passed in, so test/powermode.test.js drives it with fakes. */

const POLL_MS = 20000;

class PowerMode {
  /**
   * deps: {
   *   blocker:   { start(type) → id, stop(id), isStarted(id) }   (electron powerSaveBlocker)
   *   getWin:    () → BrowserWindow | null                       (the Studio window)
   *   recorder:  () → { job, stageWin, warmStage(base, project), disposeStage() } | null   (or the object itself)
   *   studioUrl: () → "http://127.0.0.1:port" | ""
   *   project:   () → the open project folder | ""
   *   fetchJson: async (url) → object                            (GET; throws when the server is unreachable)
   *   log, setInterval, clearInterval                            (timers injectable for tests)
   * }
   */
  constructor(deps) {
    this.d = Object.assign({ log: () => {}, setInterval, clearInterval, pollMs: POLL_MS }, deps);
    this.on = false;
    this.blockId = null;
    this.timer = null;
    this.parked = false;
    this.since = 0;
  }

  _rec() { const r = this.d.recorder; return typeof r === "function" ? r() : r; }

  state() {
    return { on: this.on, blocking: this.blocking(), parked: this.parked, since: this.since };
  }

  blocking() {
    const b = this.d.blocker;
    return this.blockId !== null && !!b && (!b.isStarted || b.isStarted(this.blockId));
  }

  _throttle(on) {
    const w = this.d.getWin && this.d.getWin();
    if (!w || (w.isDestroyed && w.isDestroyed())) return;
    try { w.webContents.setBackgroundThrottling(!!on); } catch (e) { this.d.log(`power: throttling ${e.message}`); }
  }

  async enter() {
    if (this.on) return Object.assign({ ok: true }, this.state());
    const rec = this._rec();
    if (rec && rec.job) return { ok: false, error: "stop the recording first" };
    this.on = true; this.since = Date.now();
    this._throttle(true);
    // park the hidden recording stage: destroyed now, warmed again on Resume (or by Record itself, which warms it)
    if (rec && rec.stageWin) { try { rec.disposeStage(); } catch (_) {} }
    this.parked = true;
    this.d.log("power: upload-only mode on (window throttled, recording stage parked)");
    await this.check();
    if (!this.timer) this.timer = this.d.setInterval(() => { this.check().catch(() => {}); }, this.d.pollMs);
    return Object.assign({ ok: true }, this.state());
  }

  /** While on: hold the suspension blocker exactly while a job runs. */
  async check() {
    if (!this.on) { this._unblock(); return false; }
    let running = [];
    const base = this.d.studioUrl && this.d.studioUrl();
    if (base) {
      try { const j = await this.d.fetchJson(`${base}/live/jobs`); running = (j && j.running) || []; } catch (_) { running = []; }
    }
    if (!this.on) return false;  // Resume came while asking
    if (running.length) this._block(); else this._unblock();
    return running.length > 0;
  }

  _block() {
    if (this.blocking()) return;
    try { this.blockId = this.d.blocker.start("prevent-app-suspension"); this.d.log("power: keeping the computer awake while jobs run"); }
    catch (e) { this.blockId = null; this.d.log(`power: blocker ${e.message}`); }
  }

  _unblock() {
    if (this.blockId === null) return;
    try { if (this.blocking()) this.d.blocker.stop(this.blockId); } catch (_) {}
    this.blockId = null;
    this.d.log("power: no job runs — the computer may sleep again");
  }

  async exit(why = "") {
    if (!this.on && !this.parked) return Object.assign({ ok: true }, this.state());
    this.on = false;
    if (this.timer) { this.d.clearInterval(this.timer); this.timer = null; }
    this._unblock();
    this._throttle(false);
    const wasParked = this.parked;
    this.parked = false;
    const rec = this._rec(), base = this.d.studioUrl && this.d.studioUrl();
    if (wasParked && rec && !rec.job && base) {
      try { await rec.warmStage(base, (this.d.project && this.d.project()) || ""); }
      catch (e) { this.d.log(`power: warm stage ${e.message}`); }
    }
    this.d.log(`power: upload-only mode off${why ? " (" + why + ")" : ""}`);
    return Object.assign({ ok: true }, this.state());
  }

  /** Quitting: let go of the blocker and the timer without warming anything. */
  dispose() {
    this.on = false; this.parked = false;
    if (this.timer) { this.d.clearInterval(this.timer); this.timer = null; }
    this._unblock();
  }
}

module.exports = { PowerMode, POLL_MS };
