"use strict";
/* Export when plugged in — the desktop side.

   The Studio server decides whether an export waits for the charger (khordegir/plugged.py: Linux reads
   /sys/class/power_supply itself, which is trusted first; Windows / macOS ask the OS). The app adds what Electron
   knows: powerMonitor 'on-ac' / 'on-battery' and isOnBatteryPower(), sent to POST /live/power {onBattery, source:
   "desktop"} at start, on every change and every 60 s (the server ignores a reading older than 3 minutes). On
   'on-ac' the server starts every export waiting for power at once (the background exporter would see it within a
   few seconds by itself, and it does so with the app closed too).

   Pure of Electron: everything it touches is passed in, so test/acpower.test.js drives it with fakes. */

const REFRESH_MS = 60000;

class AcPower {
  /**
   * deps: {
   *   monitor:  { on(event, fn), removeListener?(event, fn), isOnBatteryPower() → bool }   (electron powerMonitor)
   *   getBase:  () → "http://127.0.0.1:port" | ""                                         (the Studio server)
   *   post:     async (url, body) → object                                                 (POST JSON)
   *   log, setInterval, clearInterval
   * }
   */
  constructor(deps) {
    this.d = Object.assign({ log: () => {}, setInterval, clearInterval, refreshMs: REFRESH_MS }, deps);
    this.onBattery = null;
    this.timer = null;
    this.sent = null;      // the last reading the server took
    this._on = {};
  }

  read() {
    const m = this.d.monitor;
    try { return m && typeof m.isOnBatteryPower === "function" ? !!m.isOnBatteryPower() : null; } catch (_) { return null; }
  }

  async send(onBattery, why) {
    if (onBattery !== undefined) this.onBattery = onBattery;
    const base = this.d.getBase && this.d.getBase();
    if (!base || this.onBattery === null) return null;
    try {
      const r = await this.d.post(`${base}/live/power`, { onBattery: this.onBattery, source: "desktop" });
      this.sent = this.onBattery;
      if (why && r && Array.isArray(r.started) && r.started.length) this.d.log(`power: ${why} — started ${r.started.join(", ")} (Export when plugged in)`);
      return r;
    } catch (e) {
      this.d.log(`power: could not tell the Studio server (${e.message})`);
      return null;
    }
  }

  start() {
    const m = this.d.monitor;
    if (m && typeof m.on === "function") {
      this._on["on-ac"] = () => { this.d.log("power: charger connected"); this.send(false, "plugged in"); };
      this._on["on-battery"] = () => { this.d.log("power: on battery"); this.send(true, "on battery"); };
      for (const [ev, fn] of Object.entries(this._on)) { try { m.on(ev, fn); } catch (_) {} }
    }
    this.send(this.read());
    if (!this.timer) this.timer = this.d.setInterval(() => this.send(this.read()), this.d.refreshMs);
    return this;
  }

  stop() {
    const m = this.d.monitor;
    if (m && typeof m.removeListener === "function") for (const [ev, fn] of Object.entries(this._on)) { try { m.removeListener(ev, fn); } catch (_) {} }
    this._on = {};
    if (this.timer) { this.d.clearInterval(this.timer); this.timer = null; }
  }
}

module.exports = { AcPower, REFRESH_MS };
