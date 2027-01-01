/* Presenter Studio — ONE camera for the whole Studio (docs/CAMERA-SETTINGS-PLAN.md).

   The Camera panel's picker and Preferences → Recording → Camera both choose it; the stage preview (iframe), the cutout,
   the raw camera recording and the webcam PiP all use this one MediaStream. A stand-alone stage page (the desktop app's
   off-screen recording stage) opens exactly the same device and mode from the live presenter state (`camera`).

     const cam = KhCamera.create({ onStatus })        cam.open(cfg?) → MediaStream (one in flight; reused while live)
     cam.select(deviceId, label) · cam.setMode({width, height, fps, aspect}) · cam.release() · cam.subscribe(fn)
     cam.devices() → [{deviceId, label, named, current}] · cam.thumbnail(deviceId) → data URL
     cam.controls() → hardware controls from getCapabilities() (supported or not, with range / options / value)
     cam.applyHardware({exposureMode: "manual", exposureTime: 100, …}) → {applied, unsupported, failed}
   Pure helpers (Node tests): matchDevice · constraints · explain · modesFor · controlsFrom · flickerTime

   Recovery: a track that ends (unplugged, taken by another app) or a devicechange re-opens the chosen camera — matched by
   id, then by its name (ids change with the Studio's port / cleared site data) — with a back-off; never an exact-id
   hard fail. */
(function (root) {
  "use strict";
  const MODES = [
    { id: "2160p", w: 3840, h: 2160, name: "4K 3840×2160" }, { id: "1440p", w: 2560, h: 1440, name: "1440p 2560×1440" },
    { id: "1080p", w: 1920, h: 1080, name: "1080p 1920×1080" }, { id: "720p", w: 1280, h: 720, name: "720p 1280×720" },
    { id: "480p", w: 854, h: 480, name: "480p 854×480" },
  ];
  const FPS = [24, 25, 30, 50, 60];
  // hardware controls (W3C MediaStream Image Capture) in the order the panel shows them
  const HW = [
    ["exposureMode", "Exposure", "mode"], ["exposureCompensation", "Exposure compensation", "range"], ["exposureTime", "Exposure time", "range"],
    ["iso", "ISO / gain", "range"],
    ["whiteBalanceMode", "White balance", "mode"], ["colorTemperature", "Colour temperature (K)", "range"],
    ["focusMode", "Focus", "mode"], ["focusDistance", "Focus distance", "range"],
    ["zoom", "Zoom (camera)", "range"], ["pan", "Pan (camera)", "range"], ["tilt", "Tilt (camera)", "range"],
    ["brightness", "Brightness", "range"], ["contrast", "Contrast", "range"], ["saturation", "Saturation", "range"], ["sharpness", "Sharpness", "range"],
    ["backlightCompensation", "Backlight compensation", "bool"], ["powerLineFrequency", "Anti-flicker (power line)", "mode"], ["torch", "Torch / light", "bool"],
  ];
  const DEP = { exposureTime: ["exposureMode", "manual"], iso: ["exposureMode", "manual"], colorTemperature: ["whiteBalanceMode", "manual"], focusDistance: ["focusMode", "manual"] };
  const norm = (s) => String(s || "").toLowerCase().replace(/\([0-9a-f]{4}:[0-9a-f]{4}\)/g, "").replace(/[^a-z0-9]+/g, " ").trim();

  // ---------------------------------------------------------------- pure helpers
  /** The device to open for a saved choice {deviceId, label}: same id, else same name, else null (= system default). */
  function matchDevice(devs, cfg) {
    const vids = (devs || []).filter((d) => !d.kind || d.kind === "videoinput");
    if (!cfg || (!cfg.deviceId && !cfg.label)) return null;
    const byId = cfg.deviceId && vids.find((d) => d.deviceId === cfg.deviceId);
    if (byId) return byId;
    const want = norm(cfg.label);
    if (!want) return null;
    return vids.find((d) => norm(d.label) === want) || vids.find((d) => norm(d.label) && (norm(d.label).includes(want) || want.includes(norm(d.label)))) || null;
  }
  /** getUserMedia constraints for a camera config. `dev` = the matched device (exact id only when it is really there). */
  function constraints(cfg, dev, opts) {
    cfg = cfg || {}; opts = opts || {};
    const v = { width: { ideal: +cfg.width || 1280 }, height: { ideal: +cfg.height || 720 }, frameRate: { ideal: +cfg.fps || 30 } };
    if (cfg.aspect && cfg.aspect !== "native") { const [a, b] = String(cfg.aspect).split(":").map(Number); if (a && b) v.aspectRatio = { ideal: a / b }; }
    if (dev && dev.deviceId) v.deviceId = { exact: dev.deviceId };
    else if (cfg.deviceId && opts.idealId !== false) v.deviceId = { ideal: cfg.deviceId };
    if (opts.ptz) { v.pan = true; v.tilt = true; v.zoom = true; }
    return { audio: false, video: v };
  }
  /** A camera error in plain words, with what to do about it. */
  function explain(e) {
    const n = (e && e.name) || "", m = String((e && e.message) || e || "");
    if (n === "NotAllowedError" || n === "PermissionDeniedError" || /permission|denied|not allowed/i.test(m))
      return { code: "denied", title: "Camera permission is blocked", hint: "Allow the camera: click the camera icon in the address bar (or Settings → Privacy → Camera) and allow it for this Studio, then press Retry. On macOS also System Settings → Privacy & Security → Camera." };
    if (n === "NotReadableError" || n === "TrackStartError" || n === "AbortError" || /could not start|in use|busy|device in use/i.test(m))
      return { code: "busy", title: "The camera is in use by another app", hint: "Close Zoom / Teams / Meet / OBS / the Camera app (or another Studio tab), then press Retry. A USB camera: unplug it and plug it back in." };
    if (n === "NotFoundError" || n === "DevicesNotFoundError" || (n === "OverconstrainedError" && /deviceId/i.test((e && e.constraint) || m)))
      return { code: "notfound", title: "That camera is not connected", hint: "Plug it in (the Studio re-opens it by itself when it comes back) or pick another camera in the list." };
    if (n === "OverconstrainedError")
      return { code: "mode", title: "The camera can not do that resolution / frame rate", hint: "Pick a lower resolution or frame rate — the Studio already fell back to what the camera can do." };
    if (n === "SecurityError" || /secure/i.test(m))
      return { code: "insecure", title: "The browser blocks the camera on this address", hint: "Open the Studio at http://127.0.0.1:… or http://localhost:… (cameras need a secure address)." };
    if (n === "NoCamera") return { code: "nocamera", title: "No camera found", hint: "Connect a camera (USB webcam, or a phone / DSLR as a webcam) — it appears in the list by itself." };
    return { code: "other", title: "Camera: " + (m || n || "unknown error"), hint: "Press Retry; if it keeps failing, pick another camera or restart the Studio." };
  }
  /** Standard modes the camera can do (from getCapabilities' max width / height), best first. */
  function modesFor(caps) {
    const mw = caps && caps.width && caps.width.max, mh = caps && caps.height && caps.height.max;
    if (!mw || !mh) return MODES.filter((m) => m.h <= 1080).map((m) => Object.assign({ supported: true, unknown: true }, m));
    return MODES.map((m) => Object.assign({ supported: m.w <= mw + 1 && m.h <= mh + 1 }, m));
  }
  function fpsFor(caps) {
    const mx = caps && caps.frameRate && caps.frameRate.max;
    return FPS.map((f) => ({ fps: f, supported: !mx || f <= mx + 0.5 }));
  }
  /** Every hardware control: {key, label, kind, supported, min, max, step, options, value, needs} */
  function controlsFrom(caps, settings) {
    caps = caps || {}; settings = settings || {};
    return HW.map(([key, label, kind]) => {
      const c = caps[key], out = { key, label, kind, supported: false, value: settings[key] };
      if (kind === "mode") { if (Array.isArray(c) && c.length) Object.assign(out, { supported: c.length > 1 || key === "powerLineFrequency", options: c.slice() }); }
      else if (kind === "bool") { if (c === true || (Array.isArray(c) && c.includes(true))) out.supported = true; }
      else if (c && typeof c === "object" && isFinite(c.max) && c.max > c.min) Object.assign(out, { supported: true, min: c.min, max: c.max, step: c.step || (c.max - c.min) / 100 });
      if (DEP[key]) out.needs = DEP[key];
      if (!out.supported) out.why = "Not available on this camera / browser" + (key === "powerLineFrequency" ? " — the Studio uses the exposure time instead (Anti-flicker below)" : "");
      return out;
    });
  }
  /** Anti-flicker without a power-line control: an exposure time that is a whole number of light pulses.
      Chrome's exposureTime is in 100 µs units: 50 Hz mains → 100 Hz flicker → 1/100 s = 100; 60 Hz → 1/120 s ≈ 83. */
  function flickerTime(hz, current, range) {
    const unit = hz === 60 ? 1e4 / 120 : 1e4 / 100;
    const lo = range && isFinite(range.min) ? range.min : 0, hi = range && isFinite(range.max) ? range.max : 1e9;
    let n = Math.max(1, Math.round((+current || unit) / unit));
    let t = n * unit;
    while (t > hi && n > 1) { n -= 1; t = n * unit; }
    return Math.max(lo, Math.min(hi, Math.round(t * 100) / 100));
  }

  // ---------------------------------------------------------------- the shared camera
  function create(opts) {
    opts = opts || {};
    const md = () => (root.navigator && navigator.mediaDevices) || null;
    const C = {
      config: Object.assign({ deviceId: "", label: "", width: 1280, height: 720, fps: 30, aspect: "native", hw: {} }, opts.config || {}),
      stream: null, opening: null, openingKey: "", subs: [], error: null, info: null, retry: 0, retryTimer: 0, keep: 0, released: false, ptzOk: null,
      status: opts.onStatus || (() => {}),
    };
    const key = (c) => [c.deviceId, c.label, c.width, c.height, c.fps, c.aspect].join("|");
    const live = () => !!(C.stream && C.stream.getVideoTracks().some((t) => t.readyState === "live"));
    function emit() { C.subs.slice().forEach((fn) => { try { fn(C.stream, C.info, C.error); } catch (e) { console.error("camera subscriber", e); } }); }
    async function list() { const m = md(); if (!m || !m.enumerateDevices) return []; try { return (await m.enumerateDevices()).filter((d) => d.kind === "videoinput"); } catch (_) { return []; } }
    async function gum(c) { return md().getUserMedia(c); }
    async function openNow(cfg) {
      const m = md();
      if (!m || !m.getUserMedia) throw Object.assign(new Error("no camera API in this browser"), { name: "SecurityError" });
      const devs = await list();
      if (!devs.length) throw Object.assign(new Error("no camera"), { name: "NoCamera" });
      const dev = matchDevice(devs, cfg);
      if ((cfg.deviceId || cfg.label) && !dev && devs.some((d) => d.label)) C.warn = `“${cfg.label || "the saved camera"}” is not connected — using ${devs[0].label || "the system default"}`;
      else C.warn = "";
      let s = null, lastErr = null;
      // PTZ first (a camera that can pan / tilt / zoom only shows those controls when asked), then plain, then any mode
      const tries = [constraints(cfg, dev, { ptz: C.ptzOk !== false }), constraints(cfg, dev), { audio: false, video: dev ? { deviceId: { exact: dev.deviceId } } : true }];
      for (let i = 0; i < tries.length && !s; i++) {
        try { s = await gum(tries[i]); if (i === 0) C.ptzOk = true; }
        catch (e) {
          lastErr = e;
          if (i === 0) C.ptzOk = false;
          if (e && (e.name === "NotAllowedError" || e.name === "NotReadableError" || e.name === "SecurityError")) break; // a mode change will not help
        }
      }
      if (!s) throw lastErr || new Error("camera failed");
      return s;
    }
    function describe(s) {
      const t = s && s.getVideoTracks()[0]; if (!t) return null;
      const st = t.getSettings ? t.getSettings() : {};
      return { label: t.label, deviceId: st.deviceId || "", width: st.width || 0, height: st.height || 0, fps: Math.round((st.frameRate || 0) * 100) / 100,
        asked: { width: C.config.width, height: C.config.height, fps: C.config.fps },
        short: !!(st.width && st.height && (st.width < C.config.width - 1 || st.height < C.config.height - 1 || (st.frameRate && st.frameRate < C.config.fps - 0.6))) };
    }
    async function adopt(s) {
      const old = C.stream;
      C.stream = s; C.error = null; C.retry = 0; C.released = false;
      C.info = describe(s);
      const t = s.getVideoTracks()[0];
      if (t) {
        // remember the real name: the next start (or another page) finds it even when its id changed
        const st = t.getSettings ? t.getSettings() : {};
        // (not while a fallback camera stands in for the chosen one: that one is re-opened when it comes back)
        if (st.deviceId && !C.warn) { C.config.deviceId = st.deviceId; C.config.label = t.label || C.config.label; }
        t.addEventListener("ended", () => { if (C.stream === s && !C.released) { C.openKey = ""; lost("the camera stopped (unplugged, or taken by another app)"); } });
      }
      if (old && old !== s) old.getTracks().forEach((x) => x.stop());
      if (C.config.hw && Object.keys(C.config.hw).length) await applyHardware(C.config.hw, true).catch(() => {});
      C.status(C.warn ? C.warn : C.info ? `${C.info.label || "camera"} · ${C.info.width}×${C.info.height} @ ${C.info.fps} fps${C.info.short ? " (asked " + C.config.width + "×" + C.config.height + " @ " + C.config.fps + ")" : ""}` : "", !!C.warn && "warn");
      emit();
      return s;
    }
    function lost(why) {
      C.error = Object.assign(explain({ name: "NotFoundError", message: why }), { title: "Camera lost — " + why });
      C.status(C.error.title, true);
      emit();
      scheduleRetry();
    }
    function scheduleRetry() {
      clearTimeout(C.retryTimer);
      if (C.released || C.retry >= 6) return;
      const ms = [250, 1000, 2500, 5000, 8000, 12000][C.retry++];
      C.retryTimer = setTimeout(() => { if (!C.released && !live()) open().catch(() => {}); }, ms);
    }
    function open(cfg) {
      if (cfg) Object.assign(C.config, cfg);
      C.released = false;
      const k = key(C.config);
      if (live() && C.openKey === k) return Promise.resolve(C.stream);
      if (C.opening && C.openingKey === k) return C.opening;
      const myCfg = Object.assign({}, C.config);
      const sameDevice = C.stream && C.info && (myCfg.deviceId === C.info.deviceId || !myCfg.deviceId);
      // the same camera in another mode: many cameras can not be opened twice → close it first
      if (sameDevice && C.stream) { C.stream.getTracks().forEach((t) => t.stop()); C.stream = null; }
      C.openingKey = k;
      const p = openNow(myCfg).then(async (s) => {
        if (C.opening !== p) { s.getTracks().forEach((t) => t.stop()); return C.stream; } // a newer choice won
        C.opening = null; C.openKey = k;
        return adopt(s);
      }).catch((e) => {
        if (C.opening === p) C.opening = null;
        C.error = explain(e); C.error.raw = (e && (e.name + ": " + e.message)) || String(e);
        C.status(C.error.title, true); emit();
        if (C.error.code === "busy" || C.error.code === "notfound") scheduleRetry();
        throw e;
      });
      C.opening = p;
      return p;
    }
    function release() {
      C.released = true; clearTimeout(C.retryTimer);
      if (C.stream) C.stream.getTracks().forEach((t) => t.stop());
      C.stream = null; C.openKey = ""; C.info = null; emit();
    }
    async function applyHardware(hw, quiet) {
      const t = C.stream && C.stream.getVideoTracks()[0];
      const rep = { applied: {}, unsupported: [], failed: {} };
      Object.assign(C.config.hw, hw || {});
      if (!t || !t.getCapabilities) { rep.unsupported = Object.keys(hw || {}); return rep; }
      const caps = t.getCapabilities();
      // modes before the values that need them (exposureTime needs exposureMode: manual)
      const order = Object.keys(hw || {}).sort((a, b) => (/Mode$/.test(b) ? 1 : 0) - (/Mode$/.test(a) ? 1 : 0));
      for (const k of order) {
        let v = hw[k];
        if (v === null || v === undefined || v === "") continue;
        const c = caps[k];
        if (c === undefined) { rep.unsupported.push(k); continue; }
        if (c && typeof c === "object" && !Array.isArray(c) && isFinite(c.max)) v = Math.max(c.min, Math.min(c.max, +v));
        if (Array.isArray(c) && typeof v === "string" && !c.includes(v)) { rep.unsupported.push(k); continue; }
        try { await t.applyConstraints({ advanced: [{ [k]: v }] }); rep.applied[k] = v; }
        catch (e) { rep.failed[k] = e.message || String(e); }
      }
      if (!quiet) C.status(Object.keys(rep.failed).length ? "Some camera settings were refused: " + Object.keys(rep.failed).join(", ") : "", !!Object.keys(rep.failed).length);
      return rep;
    }
    async function devices() {
      const ds = await list(), cur = C.info && C.info.deviceId;
      return ds.map((d, i) => ({ deviceId: d.deviceId, groupId: d.groupId, label: d.label || `Camera ${i + 1}`, named: !!d.label, current: !!cur && d.deviceId === cur }));
    }
    async function thumbnail(deviceId, w, h) {
      w = w || 192; h = h || 108;
      let s = null, own = false;
      if (live() && C.info && (C.info.deviceId === deviceId || !deviceId)) s = C.stream;
      else { try { s = await gum({ audio: false, video: { deviceId: { exact: deviceId }, width: { ideal: 640 }, height: { ideal: 360 } } }); own = true; } catch (e) { return { error: explain(e) }; } }
      try {
        const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.srcObject = s;
        await v.play().catch(() => {});
        await new Promise((r) => { const t0 = Date.now(); const chk = () => (v.readyState >= 2 && v.videoWidth) || Date.now() - t0 > 3000 ? r() : setTimeout(chk, 50); chk(); });
        await new Promise((r) => setTimeout(r, own ? 350 : 0)); // a just-opened camera's first frames are often black
        const c = document.createElement("canvas"); c.width = w; c.height = h;
        c.getContext("2d").drawImage(v, 0, 0, w, h);
        v.srcObject = null;
        return { url: c.toDataURL("image/jpeg", 0.7) };
      } finally { if (own && s) s.getTracks().forEach((t) => t.stop()); }
    }
    function controls() {
      const t = C.stream && C.stream.getVideoTracks()[0];
      const caps = t && t.getCapabilities ? t.getCapabilities() : {}, st = t && t.getSettings ? t.getSettings() : {};
      return { controls: controlsFrom(caps, st), modes: modesFor(caps), fps: fpsFor(caps), caps, settings: st };
    }
    // watchdog: track.stop() by the system / another part of the page, or a driver that drops the camera, does not
    // always fire `ended` — a track found ended while we still want the camera counts as lost (→ re-open with back-off)
    if (opts.watchdog !== false && typeof setInterval === "function") {
      C.watchdog = setInterval(() => {
        if (C.released || C.opening || !C.stream) return;
        const vt = C.stream.getVideoTracks();
        if (vt.length && vt.every((t) => t.readyState === "ended")) { const s = C.stream; C.stream = null; C.openKey = ""; if (s) lost("the camera stopped (unplugged, or taken by another app)"); }
      }, 700);
    }
    const m = md();
    if (m && m.addEventListener && opts.watch !== false) {
      let t = 0;
      m.addEventListener("devicechange", () => {
        clearTimeout(t);
        t = setTimeout(async () => {
          C.subs.forEach((fn) => { try { fn(C.stream, C.info, C.error, "devices"); } catch (_) {} });
          if (C.released) return;
          const ds = await list(), back = matchDevice(ds, C.config);
          if (!live() && (back || (!C.config.deviceId && ds.length))) { C.retry = 0; open().catch(() => {}); }
          else if (live() && C.warn && back) { C.openKey = ""; open().catch(() => {}); } // the chosen camera is back
        }, 500);
      });
    }
    return Object.assign(C, {
      open, release, applyHardware, devices, thumbnail, controls, live,
      track: () => (C.stream && C.stream.getVideoTracks()[0]) || null,
      select(deviceId, label) { return open({ deviceId: deviceId || "", label: label || "", hw: {} }); },
      setMode(mode) { return open(mode || {}); },
      subscribe(fn) { C.subs.push(fn); return () => { C.subs = C.subs.filter((x) => x !== fn); }; },
    });
  }

  const api = { create, matchDevice, constraints, explain, modesFor, fpsFor, controlsFrom, flickerTime, MODES, FPS, HW, norm };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.KhCamera = api;
})(typeof window !== "undefined" ? window : globalThis);
