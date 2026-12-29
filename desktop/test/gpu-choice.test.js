"use strict";
// The desktop app's own drawing GPU: NVIDIA on AC power, the onboard GPU on battery / low / hot battery (Auto),
// the user's fixed choice, KHORDEGIR_GPU overriding both, and the X11 fix for NVIDIA + Wayland kept either way.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const gpu = require("../lib/gpu");

const AC = { onAc: true, battery: 80, batteryTemp: 30 };

test("Auto: NVIDIA on AC power, onboard on battery, low or hot battery", () => {
  assert.strictEqual(gpu.chooseAppGpu({}, {}, AC, true).mode, "nvidia");
  const b = gpu.chooseAppGpu({}, { perfAppGpu: "auto" }, { onAc: false, battery: 55 }, true);
  assert.strictEqual(b.mode, "auto"); assert.match(b.why, /on battery 55%/); assert.ok(b.dropPrime);
  assert.match(gpu.chooseAppGpu({}, {}, { onAc: true, battery: 20 }, true).why, /battery low/);
  assert.match(gpu.chooseAppGpu({}, {}, { onAc: true, battery: 90, batteryTemp: 48 }, true).why, /battery hot/);
  assert.strictEqual(gpu.chooseAppGpu({}, {}, { onAc: true }, false).mode, "auto"); // no NVIDIA driver
});

test("your choice and KHORDEGIR_GPU", () => {
  assert.strictEqual(gpu.chooseAppGpu({}, { perfAppGpu: "nvidia" }, { onAc: false, battery: 40 }, true).mode, "nvidia");
  assert.strictEqual(gpu.chooseAppGpu({}, { perfAppGpu: "onboard" }, AC, true).mode, "auto");
  assert.strictEqual(gpu.chooseAppGpu({ KHORDEGIR_GPU: "off" }, { perfAppGpu: "nvidia" }, AC, true).mode, "off");
  const f = gpu.chooseAppGpu({ KHORDEGIR_GPU: "nvidia" }, { perfAppGpu: "onboard" }, { onAc: false }, true);
  assert.strictEqual(f.mode, "nvidia"); assert.ok(f.forced);
  assert.strictEqual(gpu.chooseAppGpu({ KHORDEGIR_GPU: "onboard" }, {}, AC, true).mode, "auto");
});

test("applyGpuEnvironment sets or removes the PRIME offload", () => {
  const env = {};
  const on = gpu.applyGpuEnvironment(env, { nvidia: true, prefs: {}, power: AC, exists: () => false });
  assert.ok(on.nvidia); assert.strictEqual(env.__NV_PRIME_RENDER_OFFLOAD, "1"); assert.strictEqual(env.KHORDEGIR_APP_GPU, "nvidia");
  // a "Launch using Discrete Graphics" menu entry set the offload, but we are on battery: the onboard GPU draws
  const env2 = { __NV_PRIME_RENDER_OFFLOAD: "1", __GLX_VENDOR_LIBRARY_NAME: "nvidia" };
  const off = gpu.applyGpuEnvironment(env2, { nvidia: true, prefs: {}, power: { onAc: false, battery: 50 } });
  assert.ok(!off.nvidia && off.droppedPrime); assert.strictEqual(env2.__NV_PRIME_RENDER_OFFLOAD, undefined);
  assert.strictEqual(env2.KHORDEGIR_APP_GPU, "auto");
});

test("the NVIDIA + Wayland fix (X11) stays whichever GPU draws", () => {
  for (const mode of ["nvidia", "auto"]) {
    const sw = [];
    const app = { commandLine: { appendSwitch: (k, v) => sw.push([k, v]) }, disableHardwareAcceleration() {} };
    gpu.applyChromiumSwitches(app, { KHORDEGIR_APP_GPU: mode });
    if (process.platform === "linux" && gpu.nvidiaPresent()) assert.ok(sw.some(([k, v]) => k === "ozone-platform" && v === "x11"));
    assert.ok(sw.some(([k]) => k === "disable-background-timer-throttling"));
  }
});

test("powerState reads /sys/class/power_supply and the Studio prefs", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "kh-ps-"));
  const mk = (n, f) => { fs.mkdirSync(path.join(dir, n)); for (const [k, v] of Object.entries(f)) fs.writeFileSync(path.join(dir, n, k), v + "\n"); };
  mk("AC", { type: "Mains", online: 0 });
  mk("BAT0", { type: "Battery", capacity: 41, status: "Discharging", temp: 335 });
  mk("hid", { type: "Battery", scope: "Device", capacity: 3 });
  assert.deepStrictEqual(gpu.powerState(dir), { onAc: false, battery: 41, batteryTemp: 33.5, hasBattery: true });
  fs.writeFileSync(path.join(dir, "AC", "online"), "1\n"); fs.writeFileSync(path.join(dir, "BAT0", "status"), "Charging\n");
  assert.strictEqual(gpu.powerState(dir).onAc, true);
  const cfg = fs.mkdtempSync(path.join(os.tmpdir(), "kh-cfg-"));
  fs.writeFileSync(path.join(cfg, "prefs.json"), JSON.stringify({ schema: 2, prefs: { perfAppGpu: "onboard" } }));
  assert.strictEqual(gpu.readPrefs({ KHORDEGIR_CONFIG_DIR: cfg }).perfAppGpu, "onboard");
  assert.deepStrictEqual(gpu.readPrefs({ KHORDEGIR_CONFIG_DIR: path.join(cfg, "nope") }), {});
});
