/* Camera settings — Record → Camera & cutout… (Alt+0) → Camera → "Camera settings" (docs/CAMERA-SETTINGS-PLAN.md,
   phase 3). Everything the camera can be set to, driven by what THIS camera reports (getCapabilities):

     · Presets: White wall · daylight / White wall · evening lamp / Dark room + lamp, Reset, Auto-setup for white wall
     · Mode: resolution (the camera's real modes), frame rate (+ a warning when the camera gives less), aspect
     · Check: a live picture with zebra stripes on clipped areas, a histogram, clipping / crushed / noise warnings
     · Camera (hardware): exposure / white balance / focus modes and values, zoom / pan / tilt, brightness / contrast /
       saturation / sharpness, backlight, anti-flicker (50 Hz default; without a power-line control the exposure time
       is snapped to whole light pulses) — only what the camera has; the rest is listed as "not on this camera"
     · Picture (software — any camera, same on Export): exposure, warmth, tint, brightness, contrast, saturation,
       sharpness (camera_sw.py mirrors the maths)
     · Mirror the preview only (the recording is not mirrored)
     · Recording: raw camera file on/off, codec, bitrate, resolution

   Hardware values are kept with the camera (prefs.presenter.camera.hw — or the project's presenter/camera.json) and
   re-applied every time the camera opens (a lock survives a re-open, an unplug, a restart).

   API: KhCamSettings.mount(el, api) → {render, close} · pure helpers (Node tests): meter, wallCorrection, presets,
   recOptions, swNeutral. api = {cam, cfg, save, setMode, ensureStream, params, setParams, say}. */
(function (root) {
  "use strict";
  const LW = [0.2126, 0.7152, 0.0722];
  const SW = [["ev", "Exposure (EV)", -2, 2, 0.05], ["warmth", "Warmth", -1, 1, 0.02], ["tint", "Tint (green ↔ magenta)", -1, 1, 0.02],
    ["brightness", "Brightness", -1, 1, 0.02], ["contrast", "Contrast", -0.8, 1, 0.02], ["saturation", "Saturation", -1, 1, 0.02], ["sharpness", "Sharpness", 0, 2, 0.05]];
  const SW_KEYS = SW.map((x) => x[0]);
  const swNeutral = (sw) => !sw || SW_KEYS.every((k) => !(+sw[k]));

  // ---------------------------------------------------------------- presets
  // hw values are wishes: applied only where the camera has that control (else the software settings carry it).
  // `capture` = the cutout's room mode (phase 4b): white-wall | dark-room | auto
  const PRESETS = {
    "wall-day": { name: "White wall · daylight", tip: "A white wall lit by daylight: 1080p, white balance ~5600 K, exposure kept off the wall's clipping point, anti-flicker 50 Hz",
      mode: { width: 1920, height: 1080, fps: 30 }, antiFlicker: "50",
      hw: { exposureMode: "continuous", whiteBalanceMode: "manual", colorTemperature: 5600, focusMode: "continuous", backlightCompensation: false },
      sw: { ev: -0.15, contrast: 0.04 }, capture: "white-wall" },
    "wall-lamp": { name: "White wall · evening lamp", tip: "A white wall, a warm lamp in the evening: white balance ~3200 K, a little more exposure, low-light denoise on, anti-flicker 50 Hz",
      mode: { width: 1280, height: 720, fps: 30 }, antiFlicker: "50",
      hw: { exposureMode: "continuous", whiteBalanceMode: "manual", colorTemperature: 3200, focusMode: "continuous", backlightCompensation: false },
      sw: { ev: 0.2, warmth: -0.1, saturation: -0.05 }, capture: "white-wall", denoise: true },
    "dark-lamp": { name: "Dark room + lamp", tip: "Only a lamp on you, the room dark: exposure for your face (the room stays dark, the face does not clip), ~3200 K, the dark-room cutout",
      mode: { width: 1280, height: 720, fps: 30 }, antiFlicker: "50",
      hw: { exposureMode: "continuous", exposureCompensation: -0.7, whiteBalanceMode: "manual", colorTemperature: 3200, focusMode: "continuous", backlightCompensation: false },
      sw: { ev: -0.1, contrast: 0.08, warmth: -0.06 }, capture: "dark-room", denoise: true },
  };

  // ---------------------------------------------------------------- metering (camera_sw.meter mirrors it)
  /** rgba: Uint8(Clamped)Array w×h×4; person: optional Float/Uint8 mask w×h (>0.5 / >127 = person). */
  function meter(rgba, w, h, person) {
    const n = w * h, y = new Float32Array(n), hist = new Float64Array(64);
    let clip = 0, crushed = 0, wn = 0, wc = 0, r = 0, g = 0, b = 0;
    const wall = new Uint8Array(n);
    const bandH = Math.max(1, Math.floor(h / 4)), colW = Math.max(1, Math.floor(w / 7));
    for (let j = 0, i = 0; j < h; j++) for (let x = 0; x < w; x++, i++) {
      const R = rgba[i * 4] / 255, G = rgba[i * 4 + 1] / 255, B = rgba[i * 4 + 2] / 255, L = LW[0] * R + LW[1] * G + LW[2] * B;
      y[i] = L; hist[Math.min(63, Math.floor(L * 64))] += 1;
      if (L > 0.98) clip += 1; if (L < 0.02) crushed += 1;
      const isWall = person ? !((person[i] > 1 ? person[i] / 255 : person[i]) > 0.5) : (j < bandH || x < colW || x >= w - colW);
      if (isWall) { wall[i] = 1; wn += 1; r += R; g += G; b += B; if (L > 0.98) wc += 1; }
    }
    if (!wn) { wall.fill(1); wn = n; }
    const wy = []; for (let i = 0; i < n; i++) if (wall[i]) wy.push(y[i]);
    wy.sort((a, c) => a - c);
    const lap = [];
    for (let j = 1; j < h - 1; j++) for (let x = 1; x < w - 1; x++) {
      const i = j * w + x; if (!wall[i]) continue;
      lap.push(Math.abs(4 * y[i] - y[i - 1] - y[i + 1] - y[i - w] - y[i + w]));
    }
    lap.sort((a, c) => a - c);
    const med = (a) => (a.length ? a[a.length >> 1] : 0);
    return { wallLuma: med(wy), wallRGB: [r / wn, g / wn, b / wn], clip: clip / n, wallClip: wc / wn, crushed: crushed / n,
      noise: lap.length ? med(lap) * 1.4826 / Math.sqrt(20) : 0, hist: Array.from(hist, (v) => v / n) };
  }
  /** The software half of Auto-setup for a white wall: exposure to bring the wall to `target`, warmth / tint to make it neutral. */
  function wallCorrection(m, target) {
    target = target || 0.86;
    const wl = Math.max(1e-3, +m.wallLuma || 0);
    const ev = (m.wallClip || 0) < 0.02 || wl < target ? Math.max(-1.5, Math.min(1.5, Math.log2(target / wl))) : -0.3;
    const [r, g, b] = (m.wallRGB || [1, 1, 1]).map((v) => Math.max(1e-3, +v));
    const warmth = Math.max(-1, Math.min(1, (b - r) / (0.25 * (r + b))));
    const tint = Math.max(-1, Math.min(1, (g - (r + b) / 2) / (0.15 * g)));
    const r3 = (v) => Math.round(v * 1000) / 1000;
    return { ev: r3(ev), warmth: r3(warmth), tint: r3(tint) };
  }
  /** Warnings a picture deserves (shown under the histogram). */
  function warnings(m, captureMode) {
    const out = [];
    if (!m) return out;
    if (m.wallClip > 0.03 && captureMode !== "dark-room") out.push({ code: "wall-clip", text: `The wall is clipped (${Math.round(m.wallClip * 100)} % pure white) — lower the exposure or press Auto-setup for white wall; a clipped wall hides your hair's edge` });
    else if (m.clip > 0.04) out.push({ code: "clip", text: `${Math.round(m.clip * 100)} % of the picture is clipped (zebra stripes) — lower the exposure or move the lamp back a little` });
    if (m.crushed > 0.35 && captureMode !== "dark-room") out.push({ code: "dark", text: "Much of the picture is black — more light, or the Dark room + lamp preset" });
    if (m.noise > 0.035) out.push({ code: "noise", text: `Noisy picture (σ ${(m.noise * 255).toFixed(1)} levels) — more light on you beats any setting; else lower the frame rate or lock exposure` });
    else if (m.noise > 0.02) out.push({ code: "noise-mild", text: "Some sensor noise — a little more light would clean it up" });
    if (captureMode !== "dark-room" && m.wallLuma < 0.45 && m.crushed <= 0.35) out.push({ code: "wall-grey", text: "The wall looks grey, not white — press Auto-setup for white wall (or add light on the wall)" });
    return out;
  }
  /** MediaRecorder options for the raw camera file. rec = {codec, mbps, res}, st = track settings, isType(mime) → bool. */
  function recOptions(rec, st, isType) {
    rec = rec || {}; st = st || {};
    const C = { vp9: "video/webm;codecs=vp9", vp8: "video/webm;codecs=vp8", av1: "video/webm;codecs=av01", h264: "video/mp4;codecs=avc1" };
    const order = rec.codec && C[rec.codec] ? [C[rec.codec], C.vp9, C.vp8, C.h264, "video/webm"] : [C.vp9, C.vp8, C.h264, "video/webm"];
    const mime = order.find((m) => isType && isType(m)) || "";
    const res = rec.res === "1080" ? 1080 : rec.res === "720" ? 720 : 0;
    let w = st.width || 1280, h = st.height || 720;
    if (res && h > res) { w = Math.round(w * res / h); h = res; }
    const auto = Math.round(Math.min(40e6, Math.max(12e6, w * h * (st.frameRate || 30) * 0.4)));
    const bps = +rec.mbps > 0 ? Math.round(+rec.mbps * 1e6) : auto;
    const note = rec.codec && rec.codec !== "auto" && mime !== C[rec.codec] ? `${rec.codec.toUpperCase()} is not available in this browser — using ${mime || "the browser's default"}` : "";
    return { mime, bps, scaleTo: res && (st.height || 0) > res ? { width: w, height: h } : null, note };
  }

  // ---------------------------------------------------------------- UI
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (v, st) => (Math.abs(st) >= 1 ? String(Math.round(v)) : (+v).toFixed(st < 0.1 ? 2 : 1));
  function mount(el, api) {
    const S = { el, api, timer: 0, zebra: true, last: null, busy: false };
    const $ = (id) => el.querySelector("#" + id);
    el.innerHTML = `
      <div class="row" id="csPresets">${Object.entries(PRESETS).map(([k, p]) => `<button type="button" class="chip" data-preset="${k}" title="${esc(p.tip)}">${esc(p.name)}</button>`).join("")}
        <button type="button" class="chip" id="csReset" title="Every camera setting back to automatic / the defaults (the camera choice stays)">Reset</button></div>
      <div class="row" style="margin-top:6px"><button type="button" class="chip big" id="csAuto" title="Sit where you will record. The Studio lets the camera settle, meters the wall around you, locks exposure and white balance, and corrects what is left so the wall is bright and neutral — not clipped">Auto-setup for white wall</button></div>
      <div class="stat" id="csAutoStat"></div>
      <h4>Mode</h4>
      <label class="sl"><span>Resolution</span><select id="csRes"></select><output></output></label>
      <label class="sl"><span>Frame rate</span><select id="csFps"></select><output></output></label>
      <label class="sl" title="Native = the camera's own shape"><span>Aspect</span><select id="csAspect"><option value="native">Native</option><option value="16:9">16:9</option><option value="4:3">4:3</option></select><output></output></label>
      <div class="stat" id="csGot"></div>
      <h4>Check</h4>
      <div class="cs-view"><canvas id="csPic" width="320" height="180"></canvas></div>
      <canvas id="csHist" width="320" height="56" class="cs-hist"></canvas>
      <label class="toggle" style="font-weight:400"><input type="checkbox" id="csZebra" checked> Zebra stripes on clipped (pure white) areas</label>
      <div id="csWarn" aria-live="polite"></div>
      <h4>Camera (hardware)</h4>
      <label class="sl" title="Lights flicker at twice the mains frequency; an exposure of whole flicker periods hides it. 50 Hz: Iran, Europe, most of Asia / Africa; 60 Hz: the Americas"><span>Anti-flicker</span><select id="csFlicker"><option value="50">50 Hz (default)</option><option value="60">60 Hz</option><option value="off">Off</option></select><output></output></label>
      <div id="csHw"></div>
      <div class="stat" id="csHwNo"></div>
      <h4>Picture (software — any camera, same on Export)</h4>
      <div id="csSw">${SW.map(([k, n, a, b, st]) => `<label class="sl"><span>${esc(n)}</span><input type="range" data-sw="${k}" min="${a}" max="${b}" step="${st}"><output data-swo="${k}"></output></label>`).join("")}</div>
      <label class="toggle" style="font-weight:400" title="You see yourself as in a mirror while you record; the recording and the export are not mirrored"><input type="checkbox" id="csMirPrev"> Mirror the preview only</label>
      <h4>Recording</h4>
      <label class="toggle" style="font-weight:400" title="The full-quality camera file next to each take — Export re-cuts you from it at full resolution. Off: Export uses the live cutout"><input type="checkbox" id="csRaw"> Record the raw camera file</label>
      <label class="sl"><span>Codec</span><select id="csCodec"><option value="auto">Auto (VP9)</option><option value="vp9">VP9</option><option value="vp8">VP8</option><option value="av1">AV1</option><option value="h264">H.264 (MP4)</option></select><output></output></label>
      <label class="sl"><span>Bitrate</span><select id="csMbps"><option value="0">Auto (12–40 Mbps)</option><option value="8">8 Mbps</option><option value="16">16 Mbps</option><option value="24">24 Mbps</option><option value="40">40 Mbps</option><option value="60">60 Mbps</option></select><output></output></label>
      <label class="sl"><span>Resolution</span><select id="csRecRes"><option value="same">Same as the camera</option><option value="1080">Up to 1080p</option><option value="720">Up to 720p</option></select><output></output></label>
      <div class="stat" id="csRecStat"></div>`;
    const cfg = () => api.cfg();
    const track = () => { const c = api.cam(); return c && c.track ? c.track() : null; };
    // ---- mode
    async function fillMode() {
      const c = api.cam(), k = c && c.controls ? c.controls() : { modes: [], fps: [] }, cf = cfg();
      const modes = k.modes && k.modes.length ? k.modes : (root.KhCamera ? root.KhCamera.modesFor(null) : []);
      $("csRes").innerHTML = modes.map((m) => `<option value="${m.w}x${m.h}"${m.supported ? "" : " disabled"}>${esc(m.name)}${m.supported ? "" : " — not on this camera"}</option>`).join("");
      $("csRes").value = `${cf.width}x${cf.height}`;
      const fl = k.fps && k.fps.length ? k.fps : [24, 25, 30, 50, 60].map((f) => ({ fps: f, supported: true }));
      $("csFps").innerHTML = fl.map((f) => `<option value="${f.fps}"${f.supported ? "" : " disabled"}>${f.fps} fps${f.supported ? "" : " — not on this camera"}</option>`).join("");
      $("csFps").value = String(cf.fps);
      $("csAspect").value = cf.aspect || "native";
      const info = c && c.info;
      $("csGot").textContent = info ? `The camera gives ${info.width}×${info.height} @ ${info.fps} fps` + (info.short ? ` — asked ${info.asked.width}×${info.asked.height} @ ${info.asked.fps}.` +
        (info.fps && info.fps < info.asked.fps - 0.6 ? " Lower frame rate than asked: many webcams halve it in low light (auto exposure lengthens) or at high resolutions — more light, a lower resolution, or Lock exposure." : " The camera cannot do that mode.") : "") : "Open the camera (Test camera) to see what it gives.";
      $("csGot").classList.toggle("bad", !!(info && info.short));
    }
    // ---- hardware controls
    function fillHw() {
      const c = api.cam(), k = c && c.controls ? c.controls() : { controls: [] }, hw = cfg().hw || {};
      const sup = k.controls.filter((x) => x.supported && x.key !== "powerLineFrequency"), no = k.controls.filter((x) => !x.supported);
      $("csHw").innerHTML = sup.length ? sup.map((x) => {
        const v = hw[x.key] != null ? hw[x.key] : x.value;
        const dis = x.needs && (hw[x.needs[0]] != null ? hw[x.needs[0]] : (k.settings || {})[x.needs[0]]) !== x.needs[1];
        const t = x.needs ? ` title="Needs ${esc(x.needs[0])} = ${esc(x.needs[1])}"` : "";
        if (x.kind === "mode") return `<label class="sl"${t}><span>${esc(x.label)}</span><select data-hw="${x.key}">${x.options.map((o) => `<option${o === v ? " selected" : ""}>${esc(o)}</option>`).join("")}</select><output></output></label>`;
        if (x.kind === "bool") return `<label class="toggle" style="font-weight:400"><input type="checkbox" data-hw="${x.key}"${v ? " checked" : ""}> ${esc(x.label)}</label>`;
        return `<label class="sl"${t}><span>${esc(x.label)}</span><input type="range" data-hw="${x.key}" min="${x.min}" max="${x.max}" step="${x.step}" value="${v != null ? v : x.min}"${dis ? " disabled" : ""}><output data-hwo="${x.key}">${v != null ? fmt(v, x.step) : ""}</output></label>`;
      }).join("") : '<div class="stat">This camera (or browser) offers no adjustable controls — the Picture settings below work with any camera.</div>';
      $("csHwNo").textContent = no.length ? "Not on this camera: " + no.map((x) => x.label).join(", ") + " — use Picture (software) instead." : "";
      el.querySelectorAll("[data-hw]").forEach((inp) => {
        const key = inp.dataset.hw;
        const go = async () => {
          const v = inp.type === "checkbox" ? inp.checked : inp.tagName === "SELECT" ? inp.value : +inp.value;
          const o = el.querySelector(`[data-hwo="${key}"]`); if (o) o.textContent = fmt(v, +inp.step || 1);
          await setHw({ [key]: v });
          if (inp.tagName === "SELECT") fillHw();   // a mode change enables / disables its values
        };
        if (inp.type === "range") { inp.oninput = () => { clearTimeout(inp._t); inp._t = setTimeout(go, 120); }; } else inp.onchange = go;
      });
    }
    async function setHw(change, quiet) {
      const c = api.cam(); if (!c) return null;
      const hw = Object.assign({}, cfg().hw || {}, change);
      // a manual exposure time is snapped to whole light pulses (anti-flicker) when the camera has no power-line control
      const caps = (c.controls && c.controls().caps) || {};
      const af = cfg().antiFlicker || "50";
      if (af !== "off" && !caps.powerLineFrequency && hw.exposureMode === "manual" && change.exposureTime != null && root.KhCamera)
        hw.exposureTime = root.KhCamera.flickerTime(af === "60" ? 60 : 50, hw.exposureTime, caps.exposureTime);
      const rep = c.applyHardware ? await c.applyHardware(hw, quiet) : { applied: {}, failed: {}, unsupported: [] };
      const keep = {}; Object.keys(hw).forEach((k) => { if (!rep.unsupported.includes(k) && !(k in rep.failed)) keep[k] = hw[k]; });
      api.save({ hw: keep });
      return rep;
    }
    async function applyFlicker() {
      const c = api.cam(), caps = (c && c.controls && c.controls().caps) || {}, af = cfg().antiFlicker || "50";
      if (af === "off") return;
      if (caps.powerLineFrequency) { const want = af === "60" ? "60hz" : "50hz"; const opts = Array.isArray(caps.powerLineFrequency) ? caps.powerLineFrequency : []; if (opts.includes(want)) await setHw({ powerLineFrequency: want }, true); }
      else if ((cfg().hw || {}).exposureMode === "manual" && (cfg().hw || {}).exposureTime) await setHw({ exposureTime: cfg().hw.exposureTime }, true);
    }
    // ---- software
    function swNow() { return Object.assign({}, (api.params() || {}).camSw || cfg().sw || {}); }
    function setSw(change) {
      const sw = Object.assign(swNow(), change);
      SW_KEYS.forEach((k) => { if (!+sw[k]) delete sw[k]; });
      api.save({ sw });
      api.setParams({ camSw: swNeutral(sw) ? null : sw });
      renderSw();
    }
    function renderSw() {
      const sw = swNow();
      el.querySelectorAll("[data-sw]").forEach((r) => { const k = r.dataset.sw, v = +sw[k] || 0; if (document.activeElement !== r) r.value = v; el.querySelector(`[data-swo="${k}"]`).textContent = (v > 0 && k !== "sharpness" ? "+" : "") + v.toFixed(2); });
    }
    el.querySelectorAll("[data-sw]").forEach((r) => (r.oninput = () => setSw({ [r.dataset.sw]: +r.value })));
    el.querySelectorAll("[data-sw]").forEach((r) => (r.ondblclick = () => setSw({ [r.dataset.sw]: 0 })));
    // ---- mode handlers
    $("csRes").onchange = () => { const [w, h] = $("csRes").value.split("x").map(Number); api.setMode({ width: w, height: h }).then(render); };
    $("csFps").onchange = () => api.setMode({ fps: +$("csFps").value }).then(render);
    $("csAspect").onchange = () => api.setMode({ aspect: $("csAspect").value }).then(render);
    $("csFlicker").onchange = () => { api.save({ antiFlicker: $("csFlicker").value }); applyFlicker().then(fillHw); };
    $("csZebra").onchange = () => { S.zebra = $("csZebra").checked; };
    $("csMirPrev").onchange = () => { api.save({ mirrorPreview: $("csMirPrev").checked }); api.setParams({ mirrorPreview: $("csMirPrev").checked }); };
    const rec = (change) => { api.save({ rec: Object.assign({}, cfg().rec, change) }); renderRec(); };
    $("csRaw").onchange = () => rec({ raw: $("csRaw").checked });
    $("csCodec").onchange = () => rec({ codec: $("csCodec").value });
    $("csMbps").onchange = () => rec({ mbps: +$("csMbps").value });
    $("csRecRes").onchange = () => rec({ res: $("csRecRes").value });
    function renderRec() {
      const r = cfg().rec || {};
      $("csRaw").checked = r.raw !== false; $("csCodec").value = r.codec || "auto"; $("csMbps").value = String(r.mbps || 0); $("csRecRes").value = r.res || "same";
      const t = track(), st = t && t.getSettings ? t.getSettings() : {};
      const o = recOptions(r, st, (m) => !!(root.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)));
      $("csRecStat").textContent = r.raw === false ? "Off: Export keeps the live cutout of the take (no full-resolution re-cut)." :
        `Next take: ${o.mime || "browser default"} · ${(o.bps / 1e6).toFixed(0)} Mbps${o.scaleTo ? ` · ${o.scaleTo.width}×${o.scaleTo.height}` : st.width ? ` · ${st.width}×${st.height}` : ""}${o.note ? " — " + o.note : ""}`;
      ["csCodec", "csMbps", "csRecRes"].forEach((id) => { $(id).disabled = r.raw === false; });
    }
    // ---- presets / reset / auto-setup
    async function preset(id) {
      const p = PRESETS[id]; if (!p) return;
      api.save({ antiFlicker: p.antiFlicker, hw: {} });
      await api.setMode(p.mode);
      const rep = await setHw(Object.assign({}, p.hw));
      const sw = Object.assign({}, p.sw);
      api.save({ sw, preset: id });
      const params = { camSw: swNeutral(sw) ? null : sw, capture: p.capture };
      if (p.capture === "dark-room") params.room = "dark"; else if (p.capture === "white-wall") params.room = "wall";
      if (p.denoise) params.lowlight = "auto";
      api.setParams(params);
      await applyFlicker();
      const miss = rep ? rep.unsupported.concat(Object.keys(rep.failed)) : [];
      api.say(`${p.name}: set${miss.length ? " (this camera has no " + miss.join(", ") + " — the software picture settings carry it)" : ""}`);
      render();
    }
    async function reset() {
      const c = api.cam(), caps = (c && c.controls && c.controls().caps) || {};
      const back = {};
      ["exposureMode", "whiteBalanceMode", "focusMode"].forEach((k) => { if (Array.isArray(caps[k]) && caps[k].includes("continuous")) back[k] = "continuous"; });
      if (caps.exposureCompensation) back.exposureCompensation = 0;
      if (caps.zoom && isFinite(caps.zoom.min)) back.zoom = caps.zoom.min;
      if (c && c.applyHardware && Object.keys(back).length) await c.applyHardware(back, true);
      api.save({ hw: {}, sw: {}, antiFlicker: "50", mirrorPreview: false, preset: "", rec: { raw: true, codec: "auto", mbps: 0, res: "same" } });
      api.setParams({ camSw: null, mirrorPreview: false });
      await api.setMode({ width: 1280, height: 720, fps: 30, aspect: "native" });
      api.say("Camera settings reset — automatic exposure, white balance and focus");
      render();
    }
    async function grab(w, h) {
      const t = track(); if (!t) return null;
      const v = S.video || (S.video = Object.assign(document.createElement("video"), { muted: true, playsInline: true }));
      const s = api.cam().stream;
      if (v.srcObject !== s) { v.srcObject = s; await v.play().catch(() => {}); }
      if (!v.videoWidth) return null;
      const c = S.grabC || (S.grabC = document.createElement("canvas")); c.width = w; c.height = h;
      const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(v, 0, 0, w, h);
      return g.getImageData(0, 0, w, h);
    }
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    async function autoSetup() {
      if (S.busy) return; S.busy = true;
      const st = $("csAutoStat");
      try {
        st.textContent = "Letting the camera settle on automatic…";
        await api.ensureStream();
        const c = api.cam(), caps = (c.controls && c.controls().caps) || {};
        const auto = {};
        if (Array.isArray(caps.exposureMode) && caps.exposureMode.includes("continuous")) auto.exposureMode = "continuous";
        if (Array.isArray(caps.whiteBalanceMode) && caps.whiteBalanceMode.includes("continuous")) auto.whiteBalanceMode = "continuous";
        if (caps.exposureCompensation) auto.exposureCompensation = 0;
        if (Object.keys(auto).length) await c.applyHardware(auto, true);
        api.setParams({ camSw: null });
        await sleep(1800);
        let im = await grab(160, 90); if (!im) throw new Error("no picture from the camera");
        let m = meter(im.data, 160, 90);
        // hardware: bring a clipped wall down first (exposure compensation), then lock what the camera settled on
        if (m.wallClip > 0.02 && caps.exposureCompensation) {
          st.textContent = "The wall clips — lowering the camera's exposure…";
          await c.applyHardware({ exposureCompensation: Math.max(caps.exposureCompensation.min, -1) }, true); await sleep(1200);
          im = await grab(160, 90); if (im) m = meter(im.data, 160, 90);
        }
        const t = track(), set = t && t.getSettings ? t.getSettings() : {};
        const lock = {};
        if (Array.isArray(caps.exposureMode) && caps.exposureMode.includes("manual")) { lock.exposureMode = "manual"; if (set.exposureTime) lock.exposureTime = set.exposureTime; }
        if (Array.isArray(caps.whiteBalanceMode) && caps.whiteBalanceMode.includes("manual")) { lock.whiteBalanceMode = "manual"; if (set.colorTemperature) lock.colorTemperature = set.colorTemperature; }
        if (set.exposureCompensation != null && caps.exposureCompensation) lock.exposureCompensation = set.exposureCompensation;
        if (Object.keys(lock).length) { st.textContent = "Locking exposure and white balance…"; await setHw(lock, true); await applyFlicker(); await sleep(600); im = await grab(160, 90); if (im) m = meter(im.data, 160, 90); }
        // software: what is left (the wall bright and neutral)
        const corr = wallCorrection(m);
        const sw = Object.assign({}, swNow(), corr);
        api.save({ sw, preset: "auto-wall" });
        api.setParams({ camSw: swNeutral(sw) ? null : sw, room: "wall", capture: "white-wall" });
        S.auto = { before: m, corr, locked: Object.keys(lock) };
        st.textContent = `Done: wall at ${Math.round(m.wallLuma * 100)} % → corrected ${corr.ev >= 0 ? "+" : ""}${corr.ev.toFixed(2)} EV, warmth ${corr.warmth.toFixed(2)}, tint ${corr.tint.toFixed(2)}` +
          (Object.keys(lock).length ? "; exposure and white balance locked (kept for the next start)" : "; this camera cannot lock — the software correction does it") + ". Change the lamp? Press it again.";
      } catch (e) { st.textContent = "Auto-setup could not finish: " + (e.message || e); }
      finally { S.busy = false; render(); }
    }
    el.querySelectorAll("[data-preset]").forEach((b) => (b.onclick = () => preset(b.dataset.preset)));
    $("csReset").onclick = reset;
    $("csAuto").onclick = autoSetup;
    // ---- live check (zebra + histogram), 4 times a second while shown
    async function tick() {
      if (!el.isConnected || el.closest("details") && !el.closest("details").open) return;
      const im = await grab(160, 90); if (!im) return;
      const m = S.last = meter(im.data, 160, 90);
      const pc = $("csPic").getContext("2d"), v = S.video;
      pc.drawImage(v, 0, 0, 320, 180);
      if (S.zebra) {
        const d = pc.getImageData(0, 0, 320, 180), px = d.data, ph = (Date.now() / 120) | 0;
        for (let j = 0; j < 180; j++) for (let x = 0; x < 320; x++) {
          const i = (j * 320 + x) * 4;
          if (LW[0] * px[i] + LW[1] * px[i + 1] + LW[2] * px[i + 2] > 250 && ((x + j + ph) >> 2) % 2 === 0) { px[i] = 255; px[i + 1] = 40; px[i + 2] = 200; }
        }
        pc.putImageData(d, 0, 0);
      }
      const hc = $("csHist").getContext("2d"); hc.clearRect(0, 0, 320, 56);
      const mx = Math.max(...m.hist) || 1;
      m.hist.forEach((v2, i) => { hc.fillStyle = i >= 62 ? "#ff4d6d" : i <= 1 ? "#5aa0ff" : "#c9ced8"; const hh = Math.round(52 * Math.sqrt(v2 / mx)); hc.fillRect(i * 5, 56 - hh, 4, hh); });
      const w = warnings(m, (api.params() || {}).capture);
      $("csWarn").innerHTML = w.map((x) => `<div class="stat bad" data-warn="${x.code}">⚠ ${esc(x.text)}</div>`).join("") || `<div class="stat">Wall ${Math.round(m.wallLuma * 100)} % · clipped ${(m.clip * 100).toFixed(1)} % · noise ${(m.noise * 255).toFixed(1)} levels — looks fine.</div>`;
    }
    function render() {
      fillMode(); fillHw(); renderSw(); renderRec();
      $("csFlicker").value = cfg().antiFlicker || "50";
      $("csMirPrev").checked = !!cfg().mirrorPreview;
      el.querySelectorAll("[data-preset]").forEach((b) => b.classList.toggle("on", cfg().preset === b.dataset.preset));
    }
    clearInterval(S.timer);
    S.timer = setInterval(() => { tick().catch(() => {}); }, 250);
    render();
    return { render, close() { clearInterval(S.timer); if (S.video) S.video.srcObject = null; }, preset, reset, autoSetup, setHw, setSw, tick, state: S, applyFlicker };
  }

  const api = { mount, meter, wallCorrection, warnings, recOptions, swNeutral, PRESETS, SW, SW_KEYS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.KhCamSettings = api;
})(typeof window !== "undefined" ? window : globalThis);
