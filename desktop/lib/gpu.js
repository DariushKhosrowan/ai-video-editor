"use strict";
/* Run the whole app on the NVIDIA card (PRIME render offload on hybrid laptops) and switch off every
   Chromium habit that causes stutter while recording (background throttling, occluded-window pausing). */
const fs = require("fs");

function nvidiaPresent() {
  return fs.existsSync("/proc/driver/nvidia/version");
}

/** Must run before `app.whenReady()` — the GPU process inherits this environment. */
function applyGpuEnvironment(env = process.env) {
  const mode = String(env.KHORDEGIR_GPU || "nvidia").toLowerCase(); // nvidia | auto | off
  const info = { mode, nvidia: false };
  if (process.platform !== "linux" || mode !== "nvidia" || !nvidiaPresent()) return info;
  info.nvidia = true;
  const set = (k, v) => { if (env[k] === undefined) env[k] = v; };
  set("__NV_PRIME_RENDER_OFFLOAD", "1");
  set("__GLX_VENDOR_LIBRARY_NAME", "nvidia");
  set("__VK_LAYER_NV_optimus", "NVIDIA_only");
  for (const f of ["/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "/etc/glvnd/egl_vendor.d/10_nvidia.json"]) {
    if (fs.existsSync(f)) { set("__EGL_VENDOR_LIBRARY_FILENAMES", f); break; }
  }
  return info;
}

function applyChromiumSwitches(app, env = process.env) {
  const mode = String(env.KHORDEGIR_GPU || "nvidia").toLowerCase();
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

module.exports = { applyGpuEnvironment, applyChromiumSwitches, describeGpu, nvidiaPresent };
