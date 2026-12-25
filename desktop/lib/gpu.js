"use strict";
/* Which GPU the app draws on, and Chromium's switches for smooth drawing while recording.

   The app's own drawing GPU (Preferences → Performance → App drawing GPU, prefs.json "perfAppGpu"):
     auto (default) — the NVIDIA card (PRIME render offload) on AC power; the onboard GPU on battery, below 30 % or
                      with the battery hot (kinder to the battery). Decided when the app starts.
     nvidia         — always the NVIDIA card (smoothest).
     onboard        — always the onboard GPU (also undoes the NVIDIA offload a "Launch using Discrete Graphics"
                      menu entry sets, PrefersNonDefaultGPU=true in the .desktop file).
   KHORDEGIR_GPU=nvidia|auto|onboard|off still overrides it (auto = leave it to the system).

   Whichever GPU draws, on a machine with the NVIDIA driver the app runs through X11 (XWayland): NVIDIA + Wayland made
   Chromium's GPU process crash three times and fall back to SOFTWARE drawing — the lag commit 206074d fixed. That
   switch stays as it was (applyChromiumSwitches). Pure where it matters: chooseAppGpu / powerState take everything in,
   so test/gpu-choice.test.js drives them with fakes. */
const fs = require("fs");
const os = require("os");
const path = require("path");

const LOW_BATTERY = 30;
const HOT_BATTERY_C = 45;
const PRIME_VARS = ["__NV_PRIME_RENDER_OFFLOAD", "__GLX_VENDOR_LIBRARY_NAME", "__VK_LAYER_NV_optimus", "__EGL_VENDOR_LIBRARY_FILENAMES"];

function nvidiaPresent() {
  return fs.existsSync("/proc/driver/nvidia/version");
}

/** The Studio's preferences (khordegir/prefs_store.py: ~/.khordegir/prefs.json, KHORDEGIR_CONFIG_DIR moves it). */
function readPrefs(env = process.env, home = os.homedir()) {
  try {
    const dir = env.KHORDEGIR_CONFIG_DIR || path.join(home, ".khordegir");
    const d = JSON.parse(fs.readFileSync(path.join(dir, "prefs.json"), "utf8"));
    return (d && d.prefs) || {};
  } catch (_) { return {}; }
}

/** Linux power supply: { onAc: bool|null, battery: % | null, batteryTemp: °C | null, hasBattery }. */
function powerState(root = "/sys/class/power_supply", rd = (f) => fs.readFileSync(f, "utf8").trim(), ls = (d) => fs.readdirSync(d)) {
  const st = { onAc: null, battery: null, batteryTemp: null, hasBattery: false };
  let names = [];
  try { names = ls(root); } catch (_) { return st; }
  const get = (n, k) => { try { return rd(path.join(root, n, k)); } catch (_) { return ""; } };
  const mains = [];
  for (const n of names) {
    const type = get(n, "type");
    if (type === "Battery" && get(n, "scope") !== "Device") {
      st.hasBattery = true;
      const cap = parseInt(get(n, "capacity"), 10);
      if (Number.isFinite(cap)) st.battery = st.battery == null ? cap : Math.min(st.battery, cap);
      if (get(n, "status") === "Discharging") st.onAc = false;
      const t = parseInt(get(n, "temp"), 10);
      if (Number.isFinite(t)) st.batteryTemp = t / 10;
    } else if (["Mains", "USB", "USB_C", "USB_PD"].includes(type)) {
      const o = get(n, "online");
      if (o === "0" || o === "1") mains.push(o === "1");
    }
  }
  if (mains.length && st.onAc !== false) st.onAc = mains.some(Boolean);
  else if (st.onAc == null && !st.hasBattery) st.onAc = true; // a desktop
  return st;
}

/** { mode: "nvidia" | "auto" | "off", choice, why } — the mode applyGpuEnvironment applies. Pure. */
function chooseAppGpu(env, prefs, power, hasNvidia) {
  const forced = String(env.KHORDEGIR_GPU || "").toLowerCase();
  if (["nvidia", "auto", "off", "onboard"].includes(forced)) {
    const mode = forced === "onboard" ? "auto" : forced;
    return { mode, choice: forced, why: `KHORDEGIR_GPU=${forced}`, forced: true };
  }
  const pref = String((prefs && prefs.perfAppGpu) || "auto").toLowerCase();
  if (!hasNvidia) return { mode: "auto", choice: pref, why: "no NVIDIA driver: the system GPU" };
  if (pref === "nvidia") return { mode: "nvidia", choice: pref, why: "NVIDIA always (your choice)" };
  if (pref === "onboard") return { mode: "auto", choice: pref, why: "onboard GPU always (your choice)", dropPrime: true };
  const p = power || {};
  if (p.onAc === false) return { mode: "auto", choice: "auto", why: `onboard GPU: on battery${p.battery != null ? " " + p.battery + "%" : ""}`, dropPrime: true };
  if (p.battery != null && p.battery < LOW_BATTERY) return { mode: "auto", choice: "auto", why: `onboard GPU: battery low (${p.battery}%)`, dropPrime: true };
  if (p.batteryTemp != null && p.batteryTemp >= HOT_BATTERY_C) return { mode: "auto", choice: "auto", why: `onboard GPU: battery hot (${Math.round(p.batteryTemp)} °C)`, dropPrime: true };
  return { mode: "nvidia", choice: "auto", why: p.onAc ? "NVIDIA: on AC power" : "NVIDIA" };
}

/** Must run before `app.whenReady()` — the GPU process inherits this environment. */
function applyGpuEnvironment(env = process.env, deps = {}) {
  const hasNv = deps.nvidia !== undefined ? deps.nvidia : (process.platform === "linux" && nvidiaPresent());
  const pick = chooseAppGpu(env, deps.prefs || readPrefs(env), deps.power || (process.platform === "linux" ? powerState() : {}), hasNv);
  const info = { mode: pick.mode, nvidia: false, choice: pick.choice, why: pick.why };
  env.KHORDEGIR_APP_GPU = pick.mode; // applyChromiumSwitches reads the same decision
  if (pick.dropPrime && !pick.forced && (env.__NV_PRIME_RENDER_OFFLOAD === "1" || env.DRI_PRIME)) {
    // a "discrete graphics" launcher set the offload, but the choice is the onboard GPU (battery / your choice)
    for (const k of PRIME_VARS.concat(["DRI_PRIME"])) delete env[k];
    info.droppedPrime = true;
  }
  if (pick.mode !== "nvidia" || !hasNv) return info;
  info.nvidia = true;
  const set = (k, v) => { if (env[k] === undefined) env[k] = v; };
  set("__NV_PRIME_RENDER_OFFLOAD", "1");
  set("__GLX_VENDOR_LIBRARY_NAME", "nvidia");
  set("__VK_LAYER_NV_optimus", "NVIDIA_only");
  for (const f of ["/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "/etc/glvnd/egl_vendor.d/10_nvidia.json"]) {
    if ((deps.exists || fs.existsSync)(f)) { set("__EGL_VENDOR_LIBRARY_FILENAMES", f); break; }
  }
  return info;
}

function applyChromiumSwitches(app, env = process.env) {
  const mode = String(env.KHORDEGIR_APP_GPU || env.KHORDEGIR_GPU || "nvidia").toLowerCase();
  const sw = (k, v) => (v === undefined ? app.commandLine.appendSwitch(k) : app.commandLine.appendSwitch(k, v));
  // never let Chromium throttle the studio or the off-screen stage while recording
  sw("disable-background-timer-throttling");
  sw("disable-renderer-backgrounding");
  sw("disable-backgrounding-occluded-windows");
  const disabled = ["CalculateNativeWinOcclusion", "IntensiveWakeUpThrottling"];
  if (mode === "off") { app.disableHardwareAcceleration(); sw("disable-features", disabled.join(",")); return; }
  sw("ignore-gpu-blocklist");
  sw("enable-gpu-rasterization");
  const platform = String(env.KHORDEGIR_OZONE || "").toLowerCase();
  if (process.platform === "linux" && nvidiaPresent() && platform !== "wayland") {
    // NVIDIA + Wayland: Chromium's GPU process cannot import its own buffers (eglCreateImage 0x3004), crashes 3 times
    // and falls back to SOFTWARE rendering — the cause of the lag. X11 (XWayland) is solid on NVIDIA, so use it,
    // and keep buffers inside the GPU process (no native pixmaps / zero-copy, no Vulkan).
    sw("ozone-platform", "x11");
    disabled.push("Vulkan", "VaapiVideoDecoder", "VaapiVideoEncoder", "UseOzonePlatformNativePixmaps");
    sw("disable-vulkan");
    sw("use-gl", "angle");
    sw("use-angle", "gl");
  } else {
    sw("enable-zero-copy");
    if (!env.ELECTRON_OZONE_PLATFORM_HINT) sw("ozone-platform-hint", platform || "auto");
  }
  sw("disable-features", disabled.join(","));
}

function describeGpu(info) {
  try {
    const devs = (info && info.gpuDevice) || [];
    const active = devs.find((d) => d.active) || devs[0];
    if (!active) return "unknown GPU";
    const vendor = { 0x10de: "NVIDIA", 0x8086: "Intel", 0x1002: "AMD" }[active.vendorId] || `vendor 0x${Number(active.vendorId).toString(16)}`;
    return `${vendor}${active.deviceString ? " " + active.deviceString : ""}`;
  } catch (_) { return "unknown GPU"; }
}

module.exports = { applyGpuEnvironment, applyChromiumSwitches, describeGpu, nvidiaPresent, chooseAppGpu, powerState, readPrefs, LOW_BATTERY };
