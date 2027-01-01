/* Presenter Studio — the Studio's "Camera & cutout" panel (Record → Camera & cutout…, or C).

   Puts the owner into the video without a green screen: a live white-wall cutout in the stage preview (what the take
   films), looks / layouts / backgrounds, Calibrate wall, before / after / matte views, edge + colour sliders.
   Every change goes to POST /live/presenter/set, so every stage page (the preview, the desktop app's recording stage)
   follows at once; the settings are kept in the Studio prefs (prefs.presenter).

   Hotkeys (also while recording): Alt+1 off · Alt+2 corner · Alt+3 side · Alt+4 full · Alt+5 next look · Alt+0 cutout on/off
   · Alt+9 Test camera (the raw feed, the camera picker, resolution / fps, and a plain message when the camera fails).
   While recording, the raw camera is recorded beside the take (<take>.camera.webm) with the switch timeline
   (<take>.presenter.json), so Export can redo the cutout at full quality (khordegir presenter composite).

   window.KhPresenterPanel: open() · close() · toggle() · on() · ensureStream() · switchTo(spec) · rawStart(take, clock) · rawStop()
*/
(function (root) {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const LOOKS = [["blur-room", "Blur background"], ["dim-room", "Dim & blur"], ["dark-studio", "Dark studio"], ["dark-studio-warm", "Dark studio – warm lamp"], ["dark-studio-cool", "Dark studio – cool"], ["neutral", "Neutral"], ["black", "Black"], ["calm-study", "Calm study"], ["library-window", "Library by window"], ["modern-studio", "Modern studio"], ["slide", "In front of the slide"], ["corner-bubble", "Corner bubble"]];
  const LAYOUTS = [["off", "Off", "Alt+1"], ["corner", "Corner", "Alt+2"], ["side", "Side", "Alt+3"], ["full", "Full", "Alt+4"]];
  const SLIDERS = [
    // [key, label, min, max, step, tip]
    ["chroma", "Wall tolerance", 0.02, 0.12, 0.005, "Higher keys out more of a wall that is not quite even; lower keeps colours close to the wall"],
    ["shadow", "Shadow removal", 0.40, 0.85, 0.01, "How dark a wall shadow may be and still be removed (higher removes deeper shadows)"],
    ["feather", "Edge softness", 0, 4, 0.1, "Softens the cut edge (pixels at 720p)"],
    ["choke", "Edge choke", 0, 0.15, 0.005, "Pulls the edge in a little to lose a thin wall line"],
    ["temporal", "Stability", 0, 0.9, 0.05, "Steadier edges when you hold still (higher = calmer, never ghosts on movement)"],
    ["despill", "Halo removal", 0, 1, 0.05, "Takes the wall's white out of the edge pixels"],
    ["segTrust", "Person model", 0, 1, 0.05, "How much the person model may fill what the key cannot see — a white shirt"],
    ["wrap", "Light wrap", 0, 0.8, 0.05, "The set's light bleeding onto your edges — you look inside the room"],
    ["lightStrength", "Relight", 0, 0.4, 0.01, "Key light from the set's light direction, in its colour"],
    ["rim", "Rim light", 0, 0.4, 0.01, "Edge light on the side facing the set's light"],
    ["grain", "Film grain", 0, 0.06, 0.002, "Matches the grain of the set / calm look"],
    ["autoMatch", "Auto colour match", 0, 1, 0.05, "White balance from your wall + exposure matched to the set"],
    ["exposure", "Exposure", -1, 1, 0.05, "Brighter / darker than the look (stops)"],
    ["warmth", "Warmth", -0.4, 0.4, 0.01, "Warmer / cooler than the look"],
  ];
  const P = {
    stream: null, opening: null, el: null, state: { enabled: false, params: {}, view: "cutout", autoFrame: true, guides: false, lookIdx: 0 },
    spec: {}, raw: null, sendTimer: 0, status: null, cam: null, streamSubs: [], projCam: null,
  };

  function prefs() { const p = S().prefs ? S().prefs() : {}; p.presenter = Object.assign({ enabled: false, params: {}, view: "cutout", autoFrame: true, quality: "720p" }, p.presenter || {}); return p; }
  function persist() { const p = prefs(); Object.assign(p.presenter, { enabled: P.state.enabled, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame }); if (S().savePrefs) S().savePrefs(); }
  function stageWin() { try { const f = $("stageFrame"); return f && f.contentWindow; } catch (_) { return null; } }
  function layer() { const w = stageWin(); return w && w.KhPresenterLayer; }
  function say(t, bad) { if (S().setStatus) S().setStatus(t, bad); }
  function post(change) {
    return fetch("/live/presenter/set", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(change) })
      .then((r) => r.json()).catch(() => ({ ok: false }));
  }
  function sendSoon(change, ms) {
    P.pending = Object.assign(P.pending || {}, change);
    clearTimeout(P.sendTimer);
    P.sendTimer = setTimeout(() => { const c = P.pending; P.pending = null; post(c); }, ms == null ? 120 : ms);
  }

  // ---------------------------------------------------------------- camera (camera-source.js: ONE stream for everything)
  // prefs.presenter.camera = {deviceId, label, width, height, fps, aspect, hw, sw, mirrorPreview, rec, presets} (global);
  // <project>/presenter/camera.json (Camera panel → "Remember for this project") wins over it when it exists.
  const CAM_DEF = { deviceId: "", label: "", width: 1280, height: 720, fps: 30, aspect: "native", hw: {}, sw: {}, antiFlicker: "50", mirrorPreview: false,
    rec: { raw: true, codec: "auto", mbps: 0, res: "same" } };
  function camCfg() {
    const p = prefs(), pc = p.presenter;
    if (!pc.camera) {  // first start after the update: the old Preferences camera + the old 1080p switch
      pc.camera = Object.assign({}, CAM_DEF, { deviceId: p.camDev || "", label: p.camLabel || "" }, pc.quality === "1080p" ? { width: 1920, height: 1080 } : {});
    }
    const c = Object.assign({}, CAM_DEF, pc.camera, P.projCam || {});
    c.hw = Object.assign({}, c.hw || {}); c.sw = Object.assign({}, c.sw || {}); c.rec = Object.assign({}, CAM_DEF.rec, c.rec || {});
    return c;
  }
  function saveCam(change) {
    const next = Object.assign({}, camCfg(), change || {});   // (camCfg() → prefs() replaces p.presenter: compute first)
    const p = prefs();
    p.presenter.camera = next;
    if (P.projCam) P.projCam = Object.assign({}, P.projCam, change || {});
    if (change && "deviceId" in change) { p.camDev = change.deviceId || ""; p.camLabel = change.label || ""; }
    if (S().savePrefs) S().savePrefs();
    clearTimeout(P.projTimer);
    if (P.projCam) P.projTimer = setTimeout(() => fetch("/live/presenter/camera", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ camera: P.projCam }) }).catch(() => {}), 400);
  }
  // what every stage page needs to open the same camera (the desktop app's off-screen recording stage)
  const pubCam = (c) => ({ deviceId: c.deviceId, label: c.label, width: c.width, height: c.height, fps: c.fps, aspect: c.aspect, hw: c.hw });
  function cam() {
    if (P.cam) return P.cam;
    if (!root.KhCamera) throw new Error("camera-source.js not loaded");
    P.cam = root.KhCamera.create({ config: pubCam(camCfg()), onStatus: (t, bad) => { P.camStatus = { t, bad }; if (t && bad) say(t, bad); renderCam(); } });
    P.cam.subscribe((stream, info, err, why) => {
      if (why === "devices") { fillCams(); return; }
      if (info && !P.cam.warn && info.deviceId && (info.deviceId !== camCfg().deviceId || info.label !== camCfg().label)) saveCam({ deviceId: info.deviceId, label: info.label });
      if (stream) post({ camera: pubCam(Object.assign(camCfg(), { deviceId: info ? info.deviceId : camCfg().deviceId, label: info ? info.label : camCfg().label })) });
      P.stream = stream && stream.getVideoTracks().some((t) => t.readyState === "live") ? stream : null;
      if (P.stream) P.camError = null;
      else if (err && (P.state.enabled || P.test)) P.camError = errInfo({ name: "", message: err.raw || err.title });
      P.streamSubs.forEach((fn) => { try { fn(stream, info, err); } catch (e) { console.error(e); } });
      if (P.raw && stream && P.raw.stream !== stream) { P.raw.log.push({ t: +P.raw.clock().toFixed(3), camera: "reopened" }); }
      renderCam(); fillCams(); if (P.cs && stream) P.cs.render();
    });
    return P.cam;
  }
  // ---------------------------------------------------------------- camera
  const errInfo = (e) => (root.PresenterCore && root.PresenterCore.cameraErrorInfo ? root.PresenterCore.cameraErrorInfo(e) : { code: "unknown", title: "Camera error", message: String((e && e.message) || e) });
  async function ensureStream() {
    const c = cam();
    if (c.live()) return (P.stream = c.stream);
    try {
      const s = await c.open(pubCam(camCfg()));
      P.stream = s; P.camError = null; render(); return s;
    } catch (e) {
      P.camError = errInfo(e); say("Camera: " + P.camError.title + " — " + P.camError.message, true); render();
      if (P.el && P.state.enabled) open();
      throw e;
    }
  }
  function releaseStream() {
    if (P.raw || P.test) return; // never while the raw camera is recording or Test camera shows it
    if (P.cam) P.cam.release();
    P.stream = null;
  }
  // Capture: White wall | Dark room + lamp | Auto-detect (video.yaml presenter_capture is the project's default)
  function captureNow() { return P.state.params.capture || P.projCapture || "white-wall"; }
  function setCapture(mode) {
    const ch = { capture: mode, room: mode === "dark-room" ? "dark" : mode === "auto" ? "auto" : "wall" };
    if (mode === "dark-room" && !P.state.params.cutout) { ch.cutout = true; say("Dark room + lamp: Background removal on — the room around you is removed"); }
    else say(mode === "dark-room" ? "Dark room + lamp" : mode === "auto" ? "Capture: Auto-detect (dark room + lamp when the room is dim and you are lit)" : "Capture: White wall");
    setParams(ch);
    renderCapture();   // the buttons follow the click at once (not at the next 1 s tick)
  }
  function renderCapture() {
    if (!P.el) return;
    const c = captureNow(), ls = layer() && layer().status ? layer().status() : null;
    P.el.querySelectorAll("[data-capture]").forEach((b) => { b.classList.toggle("on", b.dataset.capture === c); b.setAttribute("aria-checked", b.dataset.capture === c ? "true" : "false"); });
    const lamp = ls && ls.lamp;
    $("cpCaptureStat").textContent = c === "dark-room" ? "Only you are kept: what your lamp lights next to you and what the person model is sure is you. Background: keep your room dimmed (Background → Your room — dimmed) or replace it (Dark studio, Black, any look)." + (P.state.params.cutout ? "" : " Background removal is off — turn it on to remove the room.")
      : c === "auto" ? (lamp ? "Auto: dark room + lamp detected — only you are kept." : "Auto: white wall (switches to dark room + lamp when the room is dim and you are lit).") : "";
  }
  // Camera settings (camera-settings.js): mounted the first time it is opened
  function setParams(change) {
    if (change && change.capture === "dark-room" && !P.state.params.cutout && change.cutout == null) change = Object.assign({ cutout: true }, change);
    Object.entries(change || {}).forEach(([k, v]) => { if (v === null || v === undefined) delete P.state.params[k]; else P.state.params[k] = v; });
    persist(); post({ params: P.state.params }); render(); previewRefresh();
  }
  function camSettings() {
    if (!root.KhCamSettings) return null;
    if (!P.cs) {
      P.cs = root.KhCamSettings.mount($("cpCamSetBody"), { cam: () => cam(), cfg: camCfg, save: saveCam, setMode, ensureStream: () => ensureStream(),
        params: () => P.state.params, setParams, say });
      ensureStream().then(() => P.cs && P.cs.render()).catch(() => {});
    } else P.cs.render();
    return P.cs;
  }
  // the stored camera's software picture + preview mirror are live params (the stage and Export read params)
  function syncCamParams() {
    const c = camCfg(), sw = c.sw && Object.keys(c.sw).length ? c.sw : null;
    if (JSON.stringify(sw) !== JSON.stringify(P.state.params.camSw || null) || !!c.mirrorPreview !== !!P.state.params.mirrorPreview) {
      if (sw) P.state.params.camSw = sw; else delete P.state.params.camSw;
      if (c.mirrorPreview) P.state.params.mirrorPreview = true; else delete P.state.params.mirrorPreview;
      return true;
    }
    return false;
  }
  /** Pick a camera (the Camera panel's list, or Preferences → Recording → Camera). */
  async function useDevice(deviceId, label) {
    if (P.raw) { say("Stop the recording first — the camera can not change during a take", "warn"); renderCam(); return false; }
    if (!label && deviceId && P.cam) { const d = (await P.cam.devices()).find((x) => x.deviceId === deviceId); label = d && d.named ? d.label : ""; }
    saveCam({ deviceId: deviceId || "", label: label || "", hw: {} });
    if (P.cam && (P.cam.live() || P.state.enabled || P.cam.error)) { try { await P.cam.select(deviceId, label); } catch (_) {} }
    else if (P.cam) Object.assign(P.cam.config, { deviceId: deviceId || "", label: label || "" });
    renderCam(); return true;
  }
  async function setMode(mode) {
    if (P.raw) { say("Stop the recording first — the camera mode can not change during a take", "warn"); return false; }
    saveCam(mode);
    if (P.cam && (P.cam.live() || P.state.enabled)) { try { await P.cam.setMode(pubCam(camCfg())); } catch (_) {} }
    renderCam(); return true;
  }
  async function fillCams() {
    const sel = $("cpCam"); if (!sel || !root.KhCamera) return;
    const ds = await cam().devices(), cfg = camCfg(), cur = (P.cam.info && P.cam.info.deviceId) || cfg.deviceId;
    const match = root.KhCamera.matchDevice(ds.filter((d) => d.named || d.deviceId), cfg);
    sel.innerHTML = '<option value="">System default camera</option>' + ds.map((d) => `<option value="${esc(d.deviceId)}">${esc(d.label)}${d.named ? "" : " (allow the camera to see its name)"}</option>`).join("") +
      (cfg.deviceId && !match ? `<option value="${esc(cfg.deviceId)}" disabled>${esc(cfg.label || "Saved camera")} — not connected</option>` : "");
    sel.value = match ? match.deviceId : (ds.some((d) => d.deviceId === cur) ? cur : "");
    sel.disabled = !!P.raw;
    sel.title = P.raw ? "Stop the recording first" : "The camera for the cutout, the preview and the raw camera recording (same as Preferences → Recording → Camera)";
    $("cpCamAllow").hidden = !ds.length || ds.every((d) => d.named);
    $("cpCamNone").hidden = !!ds.length;
  }
  async function showThumbs() {
    const box = $("cpCamThumbs"); box.hidden = false; box.innerHTML = '<span class="stat">Opening each camera for a moment…</span>';
    const ds = await cam().devices(), out = [];
    for (const d of ds) {
      const r = await P.cam.thumbnail(d.deviceId);
      out.push(`<button type="button" class="chip camthumb${d.current ? " on" : ""}" data-dev="${esc(d.deviceId)}" data-label="${esc(d.named ? d.label : "")}">` +
        (r.url ? `<img alt="" src="${r.url}">` : `<span class="sw" title="${esc(r.error ? r.error.hint : "")}">${esc(r.error ? r.error.title : "no picture")}</span>`) + `<b>${esc(d.label)}</b></button>`);
      box.innerHTML = out.join("");
    }
    if (!ds.length) box.innerHTML = '<span class="stat">No camera found.</span>';
    box.querySelectorAll("[data-dev]").forEach((b) => (b.onclick = () => useDevice(b.dataset.dev, b.dataset.label).then(() => { box.querySelectorAll("[data-dev]").forEach((x) => x.classList.toggle("on", x === b)); })));
  }
  function renderCam() {
    if (!P.el) return;
    const c = P.cam, info = c && c.info, st = $("cpCamInfo");
    st.textContent = info ? `${info.label || "Camera"} · ${info.width}×${info.height} @ ${info.fps} fps${info.short ? ` — asked ${info.asked.width}×${info.asked.height} @ ${info.asked.fps}, the camera gave less` : ""}`
      : P.state.enabled ? "Opening the camera…" : "The camera opens when you turn the cutout on (or press Test camera).";
    if (c && c.warn) st.textContent = "⚠ " + c.warn;
    $("cpCamProj").checked = !!P.projCam;
    renderCapture();
  }
  async function lockExposure(on) {
    const s = await ensureStream().catch(() => null), t = s && s.getVideoTracks()[0];
    if (!t || !t.getCapabilities) return "this camera does not report its controls";
    const caps = t.getCapabilities(), adv = {};
    if (caps.exposureMode && caps.exposureMode.includes(on ? "manual" : "continuous")) adv.exposureMode = on ? "manual" : "continuous";
    if (caps.whiteBalanceMode && caps.whiteBalanceMode.includes(on ? "manual" : "continuous")) adv.whiteBalanceMode = on ? "manual" : "continuous";
    if (!Object.keys(adv).length) return "this camera / browser cannot lock exposure — set it in the camera's own app";
    const rep = await P.cam.applyHardware(adv);
    saveCam({ hw: Object.assign({}, camCfg().hw, rep.applied) });
    return Object.keys(rep.failed).length ? "could not lock: " + Object.values(rep.failed)[0] : on ? "exposure and white balance locked (kept for the next start)" : "camera back on automatic";
  }

  // ---------------------------------------------------------------- switching (also the hotkeys)
  function switchTo(spec, why) {
    P.spec = Object.assign({}, spec);
    if (P.raw) P.raw.log.push(Object.assign({ t: +P.raw.clock().toFixed(3) }, spec));
    post({ spec: P.spec, enabled: P.state.enabled });
    render(); previewRefresh();
    if (why) say(why);
  }
  function setEnabled(on) {
    P.state.enabled = !!on; persist();
    if (on) ensureStream().then(() => post({ enabled: true, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame })).catch(() => {});
    else { post({ enabled: false }); setTimeout(releaseStream, 2500); }
    if (P.raw) P.raw.log.push({ t: +P.raw.clock().toFixed(3), layout: on ? (P.spec.layout || null) : "off" });
    render();
  }
  function nextLook() {
    P.state.lookIdx = (P.state.lookIdx + 1) % LOOKS.length;
    const [id, name] = LOOKS[P.state.lookIdx];
    switchTo({ look: id }, "Look: " + name);
  }
  function onKey(ev) {
    if (!ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.code === "KeyZ" || (!ev.code && /^z$/i.test(ev.key))) { ev.preventDefault(); punchIn(); return; }
    const k = ev.code && ev.code.startsWith("Digit") ? ev.code.slice(5) : ev.key;
    const map = { 1: "off", 2: "corner", 3: "side", 4: "full" };
    if (map[k]) {
      ev.preventDefault();
      if (!P.state.enabled && map[k] !== "off") setEnabled(true);
      switchTo(Object.assign({}, P.spec, { layout: map[k] }), "Presenter: " + map[k]);
    } else if (k === "5") { ev.preventDefault(); if (!P.state.enabled) setEnabled(true); nextLook(); }
    else if (k === "0") { ev.preventDefault(); setEnabled(!P.state.enabled); say(P.state.enabled ? (P.state.params.cutout === true ? "Camera on — cutout" : "Camera on") : "Camera off"); }
    else if (k === "9") { ev.preventDefault(); openTest(); }
  }

  // ---------------------------------------------------------------- raw camera beside the take
  function pickMime() {
    const c = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/mp4;codecs=avc1", "video/webm"];
    return c.find((m) => root.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)) || "";
  }
  async function rawStart(take, clock) {
    if (!P.state.enabled || !take || !take.id || !root.MediaRecorder) return null;
    if (camCfg().rec.raw === false) return null; // Camera panel → Recording → "Record the raw camera" off
    const s = await ensureStream().catch(() => null); if (!s) return null;
    const rc = camCfg().rec || {}, st0 = s.getVideoTracks()[0].getSettings();
    const ro = root.KhCamSettings ? root.KhCamSettings.recOptions(rc, st0, (m) => !!(root.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m))) : { mime: pickMime(), bps: 0, scaleTo: null };
    const mime = ro.mime, ext = /mp4/.test(mime) ? "mp4" : "webm";
    let side = null;
    try {
      side = await (await fetch("/live/rec/camera/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ take: take.id, ext }) })).json();
    } catch (_) { side = null; }
    if (!side || !side.ok) { say("Raw camera not recorded: " + ((side && side.error) || "server unreachable"), "warn"); return null; }
    // Camera settings → Recording: codec / bitrate / an optional smaller size (a scaled clone of the one camera)
    let rs = s;
    if (ro.scaleTo) { try { const tr = s.getVideoTracks()[0].clone(); await tr.applyConstraints({ width: { ideal: ro.scaleTo.width }, height: { ideal: ro.scaleTo.height }, resizeMode: "crop-and-scale" }); rs = new MediaStream([tr]); } catch (_) { rs = s; } }
    const st = rs.getVideoTracks()[0].getSettings();
    // high bitrate (auto: 0.4 bits a pixel, 12–40 Mbps): this file is the source of the export's high-quality cutout
    const bps = ro.bps || Math.round(Math.min(40e6, Math.max(12e6, (st.width || 1280) * (st.height || 720) * (st.frameRate || 30) * 0.4)));
    const mr = new MediaRecorder(rs, Object.assign({ videoBitsPerSecond: bps }, mime ? { mimeType: mime } : {}));
    const raw = { stream: s, recStream: rs !== s ? rs : null, id: side.id, file: side.file, mr, sent: 0, chain: Promise.resolve(), clock, t0: clock(), log: [], failed: false,
      settings: { width: st.width, height: st.height, fps: st.frameRate, mime: mr.mimeType || mime, bitrate: bps } };
    raw.log.push(Object.assign({ t: +raw.t0.toFixed(3), enabled: true }, P.spec));
    // the Smart camera's zoom when the take starts (Export replays the moves from there)
    if (SC.cam && Math.abs(SC.cam.zoom - 1) > 0.004) raw.log.push({ t: +raw.t0.toFixed(3), smartZoom: SC.cam.zoom, smartEase: 0, smartWhy: "start" });
    mr.ondataavailable = (ev) => {
      if (!ev.data || !ev.data.size || raw.failed) return;
      const blob = ev.data, off = raw.sent; raw.sent += blob.size;
      raw.chain = raw.chain.then(async () => {
        for (let a = 0; a < 5; a++) {
          try { const r = await fetch(`/live/rec/append?id=${raw.id}&offset=${off}`, { method: "POST", body: blob }); if (r.ok) return; } catch (_) {}
          await new Promise((r) => setTimeout(r, 300 * (a + 1)));
        }
        raw.failed = true; say("Raw camera upload failed — the take is fine; Export will use the live cutout", "warn");
      });
    };
    mr.onstart = () => { raw.startedAt = clock(); };
    mr.start(1000);
    P.raw = raw;
    return raw;
  }
  async function rawStop(extra) {
    const raw = P.raw; if (!raw) return null;
    P.raw = null;
    await new Promise((r) => { raw.mr.onstop = r; try { raw.mr.stop(); } catch (_) { r(); } });
    if (raw.recStream) raw.recStream.getTracks().forEach((t) => t.stop());
    await raw.chain;
    const lay = layer(), st = lay ? lay.status() : {};
    const doc = Object.assign({
      version: 1, camera: raw.file.split(/[\\/]/).pop(), offset: +(raw.startedAt != null ? raw.startedAt : raw.t0).toFixed(3),
      note: "offset = seconds on the take's clock when the camera file starts; events t on the take clock",
      settings: raw.settings, look: st.state || null, params: Object.assign({}, P.state.params, { cutout: P.state.params.cutout === true }), enabled: P.state.enabled, autoFrame: P.state.autoFrame,
      plate: (st.plate && prefs().presenter.plateFile) || "presenter/plate.png", room: st.room || null, events: raw.log, failed: raw.failed,
    }, extra || {});
    try {
      const r = await (await fetch(`/live/rec/camera/stop?id=${raw.id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ presenter: doc }) })).json();
      return r;
    } catch (_) { return null; }
  }

  function rawPause(pausing) {
    const raw = P.raw; if (!raw) return;
    try { if (pausing && raw.mr.state === "recording") raw.mr.pause(); else if (!pausing && raw.mr.state === "paused") raw.mr.resume(); } catch (_) {}
  }

  // ---------------------------------------------------------------- UI
  function cssScan() {
    if (document.getElementById("cpScanCss")) return;
    const st = document.createElement("style"); st.id = "cpScanCss";
    st.textContent = `#camPanel .cp-count { font: 700 64px/1.1 system-ui, sans-serif; text-align: center; padding: 6px 0; color: var(--k-accent, #f5c84c); }
      #camPanel .chip.big { font-weight: 700; } #camPanel .stat.bad { color: var(--k-bad, #ff8a7a); } #camPanel #cpResetAll { margin-left: auto; }`;
    document.head.appendChild(st);
  }
  function css() {
    cssScan();
    if ($("camPanelCss")) return;
    const st = document.createElement("style"); st.id = "camPanelCss";
    st.textContent = `
    #camPanel { position: fixed; right: 16px; top: 56px; width: 340px; max-height: calc(100vh - 80px); overflow: auto; z-index: 900;
      background: var(--k-panel, #16181d); color: var(--k-text, #eee); border: 1px solid var(--k-line-strong, #333); border-radius: 12px;
      box-shadow: 0 18px 50px rgba(0,0,0,.45); font: 13px/1.35 Inter, system-ui, sans-serif; }
    #camPanel header { display: flex; align-items: center; gap: 8px; padding: 10px 12px; cursor: move; border-bottom: 1px solid var(--k-line-strong, #333); font-weight: 600; }
    #camPanel header .chip { padding: 3px 8px; font-size: 12px; font-weight: 500; white-space: nowrap; margin-left: auto; }
    #camPanel header .chip + .x { margin-left: 4px; }
    #camPanel header .x { margin-left: auto; background: none; border: 0; color: inherit; font-size: 18px; cursor: pointer; }
    #camPanel section { padding: 8px 12px; border-bottom: 1px solid var(--k-line-strong, #2a2d33); }
    #camPanel h4 { margin: 0 0 6px; font-size: 11px; text-transform: uppercase; letter-spacing: .06em; opacity: .7; }
    #camPanel .row { display: flex; flex-wrap: wrap; gap: 6px; }
    #camPanel button.chip { border: 1px solid var(--k-line-strong, #3a3d44); background: var(--k-surface, #1f2228); color: inherit; border-radius: 8px; padding: 5px 9px; cursor: pointer; font: inherit; }
    #camPanel button.chip.on { background: var(--k-accent, #ffcc4d); color: #111; border-color: transparent; }
    #camPanel button.look { display: flex; flex-direction: column; align-items: stretch; width: calc(50% - 3px); padding: 4px; }
    #camPanel button.look img, #camPanel button.look span.sw { width: 100%; height: 66px; object-fit: cover; border-radius: 6px; display: block; }
    #camPanel button.look b { font-weight: 600; margin-top: 3px; font-size: 12px; }
    #camPanel button.look small { opacity: .7; font-size: 10.5px; }
    #camPanel label.sl { display: grid; grid-template-columns: 112px 1fr 40px; align-items: center; gap: 6px; margin: 3px 0; }
    #camPanel label.sl output { text-align: right; opacity: .8; font-variant-numeric: tabular-nums; }
    #camPanel .stat { font-size: 11.5px; opacity: .8; }
    #camPanel .toggle { display: flex; gap: 8px; align-items: center; font-weight: 600; }
    #camPanel details summary { cursor: pointer; opacity: .85; }
    #camPanel kbd { font-size: 10px; opacity: .65; margin-left: 3px; }
    #camPanel button.camthumb { display: flex; flex-direction: column; width: calc(50% - 3px); padding: 4px; }
    #camPanel button.camthumb img, #camPanel button.camthumb span.sw { width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 6px; display: block; background: #000; font-size: 10.5px; }
    #camPanel button.camthumb b { font-size: 11px; margin-top: 3px; font-weight: 600; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    #camPanel .camerr { margin-top: 6px; padding: 8px; border-radius: 8px; background: rgba(255,80,80,.12); border: 1px solid rgba(255,90,90,.45); font-size: 12px; }
    #camPanel .camerr div { margin: 3px 0 6px; opacity: .9; }
    #camPanel #cpCamSet { margin-top: 6px; } #camPanel #cpCamSet > summary { cursor: pointer; font-weight: 600; }
    #camPanel #cpCamSetBody h4 { margin: 10px 0 4px; }
    #camPanel .cs-view canvas { width: 100%; aspect-ratio: 16 / 9; background: #000; border-radius: 8px; display: block; }
    #camPanel canvas.cs-hist { width: 100%; height: 44px; display: block; margin-top: 4px; background: rgba(127,127,127,.12); border-radius: 6px; }
    #camPanel #csGot.bad, #camPanel .stat.bad { color: var(--k-danger-text, #ff8a75); }
    #camPanel .cp-err { margin: 8px 12px 0; padding: 8px 10px; border-radius: 8px; background: rgba(255,90,60,.14); border: 1px solid rgba(255,110,80,.7); }
    #camPanel .cp-err b { display: block; margin-bottom: 2px; }
    #camPanel .cp-err button { margin-top: 6px; }
    #camPanel .cp-err button.fix { background: var(--k-accent, #ffcc4d); color: #111; border-color: transparent; font-weight: 600; }
    #camPanel #cpTest video { width: 100%; aspect-ratio: 16 / 9; background: #000; border-radius: 8px; display: block; object-fit: contain; }
    #camPanel .cp-tv { position: relative; }
    #camPanel #cpTestCut { position: absolute; inset: 0; width: 100%; height: 100%; border-radius: 8px; background: #1a1d24 center / cover no-repeat; }
    #camPanel #cpTest select { width: 100%; margin: 6px 0; }
    #camPanel #cpTestMsg.bad { color: var(--k-danger-text, #ff8a75); font-weight: 600; }
    #camPanel #cpTestMsg.ok { color: var(--k-ok, #7ddc8a); }
    #camPanel .cp-crop { position: relative; width: 100%; aspect-ratio: 16 / 9; background: #000; border-radius: 8px; overflow: hidden; margin-top: 6px; touch-action: none; }
    #camPanel .cp-crop video { width: 100%; height: 100%; object-fit: fill; display: block; }
    #camPanel .cp-crop.mirror video { transform: scaleX(-1); }
    #camPanel #cpCropRect { position: absolute; border: 2px solid var(--k-accent, #ffcc4d); box-shadow: 0 0 0 9999px rgba(0,0,0,.45); border-radius: 3px; cursor: grab; }
    #camPanel #cpCropRect:active { cursor: grabbing; }`;
    document.head.appendChild(st);
  }
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  function build() {
    if (P.el) return P.el;
    css();
    const el = document.createElement("div");
    el.id = "camPanel"; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Camera and cutout"); el.hidden = true;
    el.dataset.feature = "record.camera_panel";
    const looks = LOOKS.map(([id, name], i) => {
      const roomSw = id === "blur-room" ? "linear-gradient(135deg,#8a8f96,#c9c3b8 55%,#6f7378)" : id === "dim-room" ? "linear-gradient(135deg,#2a2c30,#4a4a4c 55%,#1d1e21)" : "";
      const thumb = roomSw ? `<span class="sw" style="background:${roomSw}"></span>` : ["dark-studio", "dark-studio-warm", "dark-studio-cool", "neutral", "black", "calm-study", "library-window", "modern-studio"].includes(id) ? `<img alt="" src="/assets/presenter/sets/${id}/thumb.jpg">`
        : `<span class="sw" style="background:${id === "slide" ? "linear-gradient(135deg,#334,#556 60%,#223)" : "linear-gradient(135deg,#2b3240,#1a1d24)"}"></span>`;
      return `<button type="button" class="chip look" data-look="${id}" data-i="${i}">${thumb}<b>${esc(name)}</b></button>`;
    }).join("");
    el.innerHTML = `
      <header data-drag>🎥 Camera &amp; cutout <button type="button" class="chip" id="cpTestBtn" title="See the raw camera, pick a camera, check resolution / fps">Test camera<kbd>Alt+9</kbd></button><button type="button" class="chip" id="cpResetAll" title="Every camera &amp; cutout setting back to the defaults: look, background, sliders, background scan, exposure lock, view">↺ Reset</button><button type="button" class="x" data-close aria-label="Close">×</button></header>
      <div class="cp-err" id="cpErr" role="alert" hidden><b id="cpErrT"></b><span id="cpErrM"></span><div class="row"><button type="button" class="chip fix" id="cpFix" hidden></button><button type="button" class="chip" id="cpRetry">Retry</button><button type="button" class="chip" id="cpErrTest">Test camera</button></div></div>
      <section id="cpTest" hidden><h4>Test camera — the raw feed</h4>
        <div class="row" id="cpTestViews" style="margin-bottom:6px"><button type="button" class="chip on" data-tv="raw" title="Exactly what the camera sends">Raw feed</button><button type="button" class="chip" data-tv="cutout" title="You cut out of the wall, over the look's background — judged right here, no stage needed">Cutout</button><button type="button" class="chip" data-tv="matte" title="White = kept, black = removed: holes in you or wall left over show at once">Matte</button></div>
        <div class="cp-tv"><video id="cpTestVideo" muted playsinline autoplay></video><canvas id="cpTestCut" width="640" height="360" hidden></canvas></div>
        <div class="stat" id="cpTestCutInfo" hidden></div>
        <select id="cpTestDev" aria-label="Camera"></select>
        <div class="stat" id="cpTestInfo">—</div>
        <div class="stat" id="cpTestMsg" role="status"></div>
        <div class="row" style="margin-top:6px"><button type="button" class="chip" id="cpTestRetry">Retry</button><button type="button" class="chip" id="cpTestClose">Close test</button></div></section>
      <section><label class="toggle"><input type="checkbox" id="cpOn"> Show me in the video (camera)<kbd>Alt+0</kbd></label>
        <div class="stat" id="cpStat">Off — nothing runs while it is off.</div></section>
      <section id="cpCamSec" data-feature="record.camera_picker"><h4>Camera</h4>
        <div class="row" style="flex-wrap:nowrap"><select id="cpCam" style="flex:1;min-width:0"></select>
          <button type="button" class="chip" id="cpCamRefresh" title="Look for cameras again (also happens by itself when one is plugged in)">↻</button>
          <button type="button" class="chip" id="cpCamPrev" title="A still from every camera, to see which is which">Previews</button></div>
        <div class="row" id="cpCamThumbs" hidden style="margin-top:6px"></div>
        <div class="stat" id="cpCamInfo"></div>
        <div class="row" style="margin-top:4px"><button type="button" class="chip" id="cpCamTest">Test camera</button>
          <button type="button" class="chip" id="cpCamAllow" hidden title="The browser shows camera names only after you allow the camera once">Allow camera (show names)</button>
          <label class="toggle" style="font-weight:400" title="Keep this camera and its settings for this project only (presenter/camera.json); other projects keep the global choice"><input type="checkbox" id="cpCamProj"> Remember for this project</label></div>
        <div class="row" id="cpCapture" role="radiogroup" aria-label="Capture" data-feature="record.capture_mode" style="margin-top:6px">
          <span class="stat" style="margin-right:4px">Capture:</span>
          <button type="button" class="chip" data-capture="white-wall" title="You in front of a plain, lit (white) wall — the classic setup">White wall</button>
          <button type="button" class="chip" data-capture="dark-room" title="A lamp on you, the rest of the room dark and dim: the Studio keeps what the lamp lights next to you and what the person model is sure is you (dark hair, a black sweater), and removes the rest — turns Background removal on">Dark room + lamp</button>
          <button type="button" class="chip" data-capture="auto" title="Picks Dark room + lamp by itself when the room is dim and you are lit">Auto-detect</button></div>
        <div class="stat" id="cpCaptureStat"></div>
        <details id="cpCamSet" data-feature="record.camera_settings"><summary>Camera settings — resolution, exposure, white balance, focus, picture, recording</summary><div id="cpCamSetBody"></div></details>
        <div class="stat" id="cpCamNone" hidden>No camera found — plug one in; it appears here by itself.</div>
</section>
      <section data-feature="presenter.crop"><h4>Camera crop</h4>
        <label class="toggle" title="Off (default): your real room — the camera picture as it is, cropped here. On: the live cutout puts you in front of a look's background (no green screen)"><input type="checkbox" id="cpCutout"> Background removal (cut me out of the room)</label>
        <div class="row" id="cpCropPresets" style="margin-top:6px"><button type="button" class="chip" data-crop="tight" title="Head and shoulders">Tight</button><button type="button" class="chip" data-crop="medium" title="Chest up">Medium</button><button type="button" class="chip" data-crop="wide" title="The whole camera picture">Wide</button></div>
        <label class="sl" title="1 = the whole picture · up to 4× (use Camera 1080p under Advanced for a sharp tight crop)"><span>Zoom</span><input type="range" id="cpZoom" min="1" max="4" step="0.05"><output id="cpZoomV"></output></label>
        <div class="cp-crop" id="cpCropBox" title="Drag the box to move the crop · scroll to zoom"><video id="cpCropVideo" muted playsinline autoplay></video><div id="cpCropRect"></div></div>
        <div class="stat" id="cpCropStat">Drag the box on the picture. The export crops the full-resolution recording the same way, so it stays sharp and matches this preview.</div>
        <div class="row" style="margin-top:6px"><button type="button" class="chip" id="cpCropTakes" title="Earlier takes of this video keep their raw camera (.camera.webm): give them this crop (and this background-removal setting) — the next Export uses it">Apply this crop to earlier takes</button></div></section>
      <section data-feature="presenter.smart" id="cpSmart"><h4>Smart camera</h4>
        <label class="toggle" title="A virtual camera operator for the natural camera: punches in on the script's hooks, key lines and dates, cuts wide ↔ close on sentence breaks, pulls back when your hands move. The take keeps its moves; Export replays them exactly"><input type="checkbox" id="cpSmartCam"> Smart camera — punch in on hooks, cut on sentences</label>
        <div class="row" id="cpSmartInt" style="margin-top:6px"><button type="button" class="chip" data-smart="calm" title="Rare, gentle eased moves">Calm</button><button type="button" class="chip" data-smart="dynamic" title="A cut every second sentence, punch-ins on hooks">Dynamic</button><button type="button" class="chip" data-smart="viral" title="Tight, a hard cut on every sentence">Viral</button></div>
        <div class="stat" id="cpSmartStat">Alt+Z punches in by hand, live (again: back out) — also with Smart camera off.</div>
        <h4 style="margin-top:8px">Smart look</h4>
        <label class="toggle" title="Exposure and white balance from your face, gently — never pumping. Off = the camera's own exposure and colour (the vignette and shadow below have their own sliders)"><input type="checkbox" id="cpLookOn"> Smart look — exposure &amp; colour from your face</label>
        <div id="cpLookOpts">
        <label class="toggle" style="font-weight:400" title="A shadow side or dark corner lifted toward its surroundings, a hot spot (window, lamp) tamed, highlights roll off"><input type="checkbox" data-look-t="even"> Even lighting</label>
        <label class="toggle" style="font-weight:400" title="A touch less redness on skin only — never a beauty filter"><input type="checkbox" data-look-t="skin"> Natural skin</label>
        <label class="toggle" style="font-weight:400" title="An edge-preserving denoise, only when the picture is dark"><input type="checkbox" data-look-t="denoise"> Low-light denoise (automatic)</label>
        <label class="toggle" style="font-weight:400" title="A warm, slightly filmic &quot;history channel&quot; grade"><input type="checkbox" data-look-t="warm"> Warm grade</label>
        <label class="toggle" style="font-weight:400" title="Takes a little shake out (the picture is 3 % tighter so no edge shows)"><input type="checkbox" data-look-t="stabilize"> Light stabilization</label>
        <label class="sl" title="Corner shadow: darker corners with a smooth falloff and a soft inner shadow along the edges — the centre (your face) never darkens (0 = none, 0.4 default, 1 = strong)"><span>Corner shadow</span><input type="range" data-look-s="vignette" min="0" max="1" step="0.01"><output data-look-o="vignette"></output></label>
        <label class="sl" title="A subtle drop shadow under a corner bubble or side window (0 = none)"><span>Shadow</span><input type="range" data-look-s="shadow" min="0" max="1" step="0.05"><output data-look-o="shadow"></output></label>
        <h4 style="margin-top:8px">Pro camera</h4>
        <div class="row"><button type="button" class="chip" id="cpPro" title="On by default for every recording: corner shadow + grade + phone-camera cleanup + room polish + a virtual camera operator (face follow, gentle punch-ins on sentence breaks). One click turns it off / on. No background removal — your real room, polished">🎬 Pro camera: On</button></div>
        <label class="sl" title="One slider for the whole Pro camera look"><span>Strength</span><input type="range" id="cpProS" min="0" max="1" step="0.05"><output id="cpProV"></output></label>
        <label class="sl" style="font-weight:400" title="Cinematic colour grade — skin tones protected"><span>Grade</span><select data-look-sel="grade"><option value="off">Off</option><option value="natural">Natural</option><option value="cinematic-warm">Cinematic warm</option><option value="moody">Moody</option></select></label>
        <label class="toggle" style="font-weight:400" title="Light temporal denoise, mild luma-only sharpening, banding / compression softening for a phone or webcam feed (Iriun)"><input type="checkbox" data-pro-t="clean"> Phone-camera cleanup</label>
        <label class="toggle" style="font-weight:400" title="A soft light around your face, darker and calmer edges, a white wall that isn't blown out, a subtle warm/cool split tone — no mask"><input type="checkbox" data-pro-t="polish"> Room polish</label>
        <label class="toggle" style="font-weight:400" title="Follows your face smoothly (no jitter), keeps headroom, zoom kept sharp for your camera's resolution"><input type="checkbox" data-pro-t="follow"> Camera operator — follow my face</label>
        <label class="toggle" style="font-weight:400" title="A light film grain that hides phone compression"><input type="checkbox" data-pro-t="grain"> Film grain</label>
        <label class="sl" style="font-weight:400" title="A soft coloured glow on the wall off to one side, like a practical lamp or LED"><span>Wall wash</span><select data-look-sel="wash"><option value="off">Off</option><option value="amber">Warm amber</option><option value="teal">Teal</option><option value="purple">Purple</option></select><select data-look-sel="washSide"><option value="left">Left</option><option value="right">Right</option></select></label>
        <div class="stat" id="cpProStat"></div>
        </div></section>
      <section><h4>Look</h4><div class="row" id="cpLooks">${looks}</div><kbd>Alt+5 next look</kbd></section>
      <section><h4>Layout</h4><div class="row" id="cpLayouts">${LAYOUTS.map(([v, n, k]) => `<button type="button" class="chip" data-layout="${v}">${n}<kbd>${k}</kbd></button>`).join("")}</div>
        <div class="row" id="cpPos" style="margin-top:6px"></div>
        <label class="sl" id="cpSizeRow"><span>Bubble size</span><input type="range" id="cpSize" min="0.14" max="0.40" step="0.01"><output id="cpSizeV"></output></label></section>
      <section><h4>Background</h4><select id="cpBg" style="width:100%">
          <option value="">The look's own</option><option value="room-blur">Your room, softly blurred (default when talking)</option><option value="room-dim">Your room — dimmed, quieted &amp; blurred</option><option value="dark-studio">Dark studio — a real dim room</option><option value="set:dark-studio-warm">Dark studio — warm lamp</option><option value="set:dark-studio-cool">Dark studio — cool</option><option value="neutral">Neutral — warm-grey paper backdrop</option><option value="black">Black — clean deep black</option><option value="stage">The slide (sharp)</option><option value="stage-blur">The slide, depth-blurred</option>
          <option value="set:calm-study">Set: Calm study</option><option value="set:library-window">Set: Library by window</option><option value="set:modern-studio">Set: Modern studio</option>
          <option value="#000000">Black</option><option value="#101418">Plain dark</option><option value="#f2efe8">Plain light</option><option value="custom">Image / video from the project…</option></select>
        <input type="text" id="cpBgFile" placeholder="img/room.jpg or loops/fire.mp4 (in the project folder)" hidden style="width:100%;margin-top:6px"></section>
      <section><h4>View</h4><div class="row" id="cpViews"><button type="button" class="chip" data-view="cutout">Cutout</button><button type="button" class="chip" data-view="before">Before</button><button type="button" class="chip" data-view="matte">Matte</button>
        <button type="button" class="chip" id="cpGuides">Guides</button><button type="button" class="chip" id="cpAuto">Auto-frame</button></div></section>
      <section id="cpRoomBg"><h4>Your room behind you</h4>
        <label class="sl" title="How much the room behind you is blurred (0.6 ≈ Google Meet)"><span>Blur</span><input type="range" data-q="bgBlur" min="0" max="1" step="0.05"><output data-qo="bgBlur"></output></label>
        <label class="sl" title="Dim & blur: how much darker the room gets"><span>Dim</span><input type="range" data-q="bgDim" min="0" max="0.8" step="0.05"><output data-qo="bgDim"></output></label>
        <label class="sl" title="Dim & blur: how much colour is taken out of the room (a calm, simple backdrop)"><span>Desaturate</span><input type="range" data-q="bgDesat" min="0" max="1" step="0.05"><output data-qo="bgDesat"></output></label></section>
      <section><label class="toggle"><input type="checkbox" id="cpPolish"> Presenter polish — natural exposure, skin, a sharp face</label>
        <label class="sl" title="0 = the camera as it is · 0.6 = default · 1 = the most (still natural, never a beauty filter)"><span>Strength</span><input type="range" data-q="polish" min="0" max="1" step="0.05"><output data-qo="polish"></output></label></section>
      <section data-feature="presenter.scan"><h4>Background scan</h4>
        <div class="row"><button type="button" class="chip big" id="cpScan" title="Step out of the picture: 5 s to walk away, then ~3 s of the empty room">Scan background (step out)</button><button type="button" class="chip" id="cpForget" title="Forget the scan of the empty room">Forget scan</button><button type="button" class="chip" id="cpLock">Lock exposure</button><button type="button" class="chip" id="cpTune" title="Sit where you record (Background removal on): measures where the key and the person model disagree inside you and on your outline, and sets how much the model may fill in">Auto-tune cutout</button></div>
        <div class="cp-count" id="cpCount" hidden aria-live="assertive"></div>
        <div class="stat" id="cpScanStat">Optional: scan the empty room once (lights as you will record). The person model then also uses it to remove the room cleanly around your hair, shoulders and hands.</div>
        <div class="stat bad" id="cpScanWarn" hidden></div></section>
      <section><details id="cpAdv"><summary>Advanced</summary>
        <label class="sl" title="Person model (default): an AI model finds you, the picture's own edges shape the cut. Room key: the old white-wall / dark-room key"><span>Matte engine</span><select id="cpMatte"><option value="">Person model (recommended)</option><option value="key">Room key (old)</option></select><output></output></label>
        <label class="sl" title="Auto = the default: Balanced · Balanced = fingers and the gap between a raised hand and your head stay apart, CPU · Fast = least CPU (Low power) · Best = always the hair + hand model"><span>Person model</span><select id="cpModel"><option value="">Auto (default)</option><option value="square">Balanced — CPU</option><option value="landscape">Fast — least CPU</option><option value="multiclass">Best — hair + hands (GPU)</option></select><output></output></label>
        <label class="sl" title="The matte Export redoes from the recorded raw camera. Auto = BMV2 with your background scan when the scan is fresh, else Best (RVM) when installed on this computer, else the Best person model with the hand detail pass, at full resolution"><span>Export matte</span><select id="cpExport"><option value="">Auto (default)</option><option value="bmv2">BMV2 + background scan</option><option value="mediapipe">Person model (Best + hand detail)</option><option value="modnet">MODNet</option><option value="rvm">Best (RVM, installed locally)</option></select><output></output></label>
        <label class="sl" title="Steadier edges when you hold still; anything that moves is never smoothed (no ghosting hand)"><span>Stability</span><input type="range" data-q="mlTemporal" min="0" max="0.8" step="0.05"><output data-qo="mlTemporal"></output></label>
        <label class="sl" title="0 = crisp edges that follow every hair · 1 = softer"><span>Edge softness</span><input type="range" data-q="edgeSoft" min="0" max="1" step="0.05"><output data-qo="edgeSoft"></output></label>
        <label class="sl" title="How much the background scan may correct the person model (0 = ignore the scan)"><span>Use of the scan</span><input type="range" data-q="plateFuse" min="0" max="1.5" step="0.05"><output data-qo="plateFuse"></output></label>
        <label class="toggle" style="font-weight:400"><input type="checkbox" id="cpMirror"> Mirror the camera</label>
        <label class="toggle" style="font-weight:400"><input type="checkbox" id="cpHd"> Camera 1080p (sharper, more CPU)</label>
        <details id="cpKeyAdv"><summary>Room key (old engine) — used only when Matte engine = Room key</summary>
      <div data-feature="presenter.room"><h4>Room</h4>
        <div class="row" id="cpRoom" role="radiogroup" aria-label="Room">
          <button type="button" class="chip" data-room="auto" title="Picks the dark-room key by itself when the picture is dim or noisy">Auto</button>
          <button type="button" class="chip" data-room="wall" title="A plain, lit wall behind you (the classic white-wall key)">White wall</button>
          <button type="button" class="chip" data-room="dark" title="Lights off / the phone lamp off: a statistical key that measures the camera's noise, follows auto exposure and keeps a black hoodie on a black sofa">Dark room</button></div>
        <div class="row" style="margin-top:6px"><button type="button" class="chip" id="cpCal">Calibrate room</button></div>
        <div class="stat" id="cpCalStat">Step out of the picture and click Calibrate room: 3 s of the empty room (lights as you will record) make the cut much cleaner — in a dark room it also measures the camera's noise.</div>
        <div class="stat" id="cpRoomStat" aria-live="polite"></div>
        <label class="sl" title="Dark room: higher sees fainter differences (more of a dark hoodie), lower ignores more noise"><span>Sensitivity</span><input type="range" id="cpSens" min="0.5" max="2" step="0.05"><output id="cpSensV"></output></label>
        <label class="sl" title="Dark room: how strongly the still room is cleaned of sensor noise before the key (0 = off)"><span>Denoise</span><input type="range" id="cpDen" min="0" max="0.95" step="0.05"><output id="cpDenV"></output></label>
        <label class="sl" title="The person model sees a brightened copy of a dark frame (the cutout keys the real picture)"><span>Lift for the model</span><select id="cpLift"><option value="auto">When dark (recommended)</option><option value="on">Always</option><option value="off">Off</option></select><output></output></label></div>
        ${SLIDERS.map(([k, n, a, b, st, tip]) => `<label class="sl" title="${esc(tip)}"><span>${esc(n)}</span><input type="range" data-p="${k}" min="${a}" max="${b}" step="${st}"><output data-o="${k}"></output></label>`).join("")}
        <div class="row" style="margin-top:6px"><button type="button" class="chip" id="cpReset">Reset sliders to the look</button></div></details></details></section>`;
    document.body.appendChild(el);
    P.el = el;
    el.querySelector("[data-close]").onclick = close;
    $("cpOn").onchange = () => setEnabled($("cpOn").checked);
    $("cpCutout").onchange = () => { P.state.params.cutout = $("cpCutout").checked; persist(); post({ params: P.state.params }); say(P.state.params.cutout ? "Background removal on" : "Background removal off — natural camera"); render(); };
    el.querySelectorAll("[data-crop]").forEach((b) => (b.onclick = () => setCrop({ preset: b.dataset.crop })));
    $("cpZoom").oninput = () => { const c = crop(); setCrop({ preset: "custom", zoom: +$("cpZoom").value, cx: c.cx, cy: c.cy }, true); };
    $("cpCropTakes").onclick = () => cropTakes();
    $("cpSmartCam").onchange = () => { setSmartCam({ on: $("cpSmartCam").checked }); say($("cpSmartCam").checked ? "Smart camera on — " + smartCfg().intensity : "Smart camera off"); };
    el.querySelectorAll("[data-smart]").forEach((b) => (b.onclick = () => setSmartCam({ intensity: b.dataset.smart })));
    $("cpLookOn").onchange = () => setLook({ on: $("cpLookOn").checked });
    el.querySelectorAll("[data-look-t]").forEach((c) => (c.onchange = () => setLook({ [c.dataset.lookT]: LOOK_TOGGLE[c.dataset.lookT][c.checked ? 0 : 1] })));
    el.querySelectorAll("[data-look-s]").forEach((r) => (r.oninput = () => setLook({ [r.dataset.lookS]: +r.value }, true)));
    // Pro camera: the one-click preset, its strength, a switch per part, the grade / wall-wash pickers
    $("cpPro").onclick = () => setPro(!proIsOn());
    $("cpProS").oninput = () => { $("cpProV").textContent = (+$("cpProS").value).toFixed(2); applyPro(+$("cpProS").value, false, true); };
    el.querySelectorAll("[data-pro-t]").forEach((c) => (c.onchange = () => setLook(proPart(c.dataset.proT, c.checked))));
    el.querySelectorAll("[data-look-sel]").forEach((x) => (x.onchange = () => setLook({ [x.dataset.lookSel]: x.value })));
    cropDrag();
    el.querySelectorAll("[data-look]").forEach((b) => (b.onclick = () => { P.state.lookIdx = +b.dataset.i; if (!P.state.enabled) setEnabled(true); switchTo({ look: b.dataset.look }, "Look: " + b.textContent.trim()); }));
    el.querySelectorAll("[data-layout]").forEach((b) => (b.onclick = () => { if (!P.state.enabled && b.dataset.layout !== "off") setEnabled(true); switchTo(Object.assign({}, P.spec, { layout: b.dataset.layout })); }));
    el.querySelectorAll("[data-view]").forEach((b) => (b.onclick = () => { P.state.view = b.dataset.view; persist(); post({ view: P.state.view }); render(); }));
    $("cpGuides").onclick = () => { P.state.guides = !P.state.guides; const l = layer(); if (l) l.guides(P.state.guides); render(); };
    $("cpAuto").onclick = () => { P.state.autoFrame = !P.state.autoFrame; persist(); post({ autoFrame: P.state.autoFrame }); render(); };
    $("cpBg").onchange = () => {
      const v = $("cpBg").value; $("cpBgFile").hidden = v !== "custom";
      if (v === "custom") return;
      const sp = Object.assign({}, P.spec); if (v) sp.bg = v; else delete sp.bg; switchTo(sp);
    };
    $("cpBgFile").onchange = () => { const f = $("cpBgFile").value.trim(); if (f) switchTo(Object.assign({}, P.spec, { bg: (/\.(mp4|webm|mov)$/i.test(f) ? "video:" : "image:") + f })); };
    $("cpSize").oninput = () => { $("cpSizeV").textContent = Math.round($("cpSize").value * 100) + "%"; sendSoon({ spec: Object.assign(P.spec, { size: +$("cpSize").value }) }); };
    el.querySelectorAll("[data-p]").forEach((r) => (r.oninput = () => {
      P.state.params[r.dataset.p] = +r.value; el.querySelector(`[data-o="${r.dataset.p}"]`).textContent = (+r.value).toFixed(2);
      persist(); sendSoon({ params: P.state.params }); previewRefresh();
    }));
    el.querySelectorAll("[data-q]").forEach((r) => (r.oninput = () => {
      P.state.params[r.dataset.q] = +r.value; el.querySelector(`[data-qo="${r.dataset.q}"]`).textContent = (+r.value).toFixed(2);
      persist(); sendSoon({ params: P.state.params }); previewRefresh();
    }));
    $("cpPolish").onchange = () => { P.state.params.polishOn = $("cpPolish").checked; persist(); post({ params: P.state.params }); render(); previewRefresh(); };
    $("cpMatte").onchange = () => { const v = $("cpMatte").value; if (v) P.state.params.matte = v; else delete P.state.params.matte; persist(); post({ params: P.state.params }); render(); previewRefresh(); };
    $("cpExport").onchange = () => { const v = $("cpExport").value; if (v) P.state.params.exportEngine = v; else delete P.state.params.exportEngine; persist(); post({ params: P.state.params }); render(); };
    $("cpModel").onchange = () => { const v = $("cpModel").value; if (v) P.state.params.segModel = v; else delete P.state.params.segModel; persist(); post({ params: P.state.params }); render(); };
    $("cpScan").onclick = () => scanBackground();
    $("cpTune").onclick = () => autoTune(false);
    $("cpForget").onclick = () => forgetScan();
    $("cpResetAll").onclick = () => resetAll();
    $("cpMirror").onchange = () => { P.state.params.mirror = $("cpMirror").checked; persist(); post({ params: P.state.params }); previewRefresh(); };
    $("cpHd").onchange = () => { prefs().presenter.quality = $("cpHd").checked ? "1080p" : "720p"; persist(); setMode($("cpHd").checked ? { width: 1920, height: 1080 } : { width: 1280, height: 720 }); };
    $("cpReset").onclick = () => { P.state.params = { cutout: P.state.params.cutout === true, crop: P.state.params.crop, mirror: P.state.params.mirror, look: P.state.params.look, smartCam: P.state.params.smartCam }; persist(); post({ params: P.state.params }); render(); previewRefresh(); };
    $("cpCal").onclick = calibrate;
    el.querySelectorAll("[data-room]").forEach((b) => (b.onclick = () => { P.state.params.room = b.dataset.room; persist(); post({ params: P.state.params }); render(); previewRefresh(); }));
    const roomSl = (id, key, def) => { $(id).oninput = () => { P.state.params[key] = +$(id).value; $(id + "V").textContent = (+$(id).value).toFixed(2); persist(); sendSoon({ params: P.state.params }); previewRefresh(); }; };
    roomSl("cpSens", "sensitivity"); roomSl("cpDen", "denoise");
    $("cpLift").onchange = () => { P.state.params.lowlight = $("cpLift").value; persist(); post({ params: P.state.params }); };
    $("cpTestBtn").onclick = () => (P.test ? closeTest() : openTest());
    $("cpErrTest").onclick = () => openTest();
    $("cpTestClose").onclick = () => closeTest();
    $("cpTestRetry").onclick = () => runTest();
    $("cpRetry").onclick = () => retryCamera();
    $("cpFix").onclick = () => runFix($("cpFix").dataset.act);
    el.querySelectorAll("[data-tv]").forEach((b) => (b.onclick = () => previewMode(b.dataset.tv)));
    $("cpTestDev").onchange = () => pickCamera($("cpTestDev").value);
    $("cpCam").onchange = () => { const o = $("cpCam").selectedOptions[0]; useDevice($("cpCam").value, o && !/allow the camera/.test(o.textContent) ? o.textContent : ""); };
    $("cpCamRefresh").onclick = () => { fillCams(); if (P.cam && !P.cam.live() && (P.state.enabled || P.cam.error)) ensureStream().catch(() => {}); };
    $("cpCamPrev").onclick = showThumbs;
    $("cpCamAllow").onclick = () => ensureStream().then(() => fillCams()).catch(() => renderCam());
    $("cpCamTest").onclick = () => openTest();
    $("cpCamSet").ontoggle = () => { if ($("cpCamSet").open) camSettings(); };
    el.querySelectorAll("[data-capture]").forEach((b) => (b.onclick = () => setCapture(b.dataset.capture)));
    $("cpCamProj").onchange = () => {
      if ($("cpCamProj").checked) { P.projCam = camCfg(); saveCam({}); say("This camera and its settings are kept for this project"); }
      else { P.projCam = null; fetch("/live/presenter/camera", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ forget: true }) }).catch(() => {}); say("This project uses the global camera again"); }
      if (P.cam) P.cam.open(pubCam(camCfg())).catch(() => {});
      if (syncCamParams()) { persist(); post({ params: P.state.params }); }
      if (P.cs) P.cs.render();
    };
    $("cpLock").onclick = async () => { P.locked = !P.locked; $("cpCalStat").textContent = await lockExposure(P.locked); render(); };
    // drag by the header
    const hd = el.querySelector("[data-drag]");
    hd.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button")) return;
      const r = el.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top;
      const mv = (ev) => { el.style.left = Math.max(0, ev.clientX - dx) + "px"; el.style.top = Math.max(40, ev.clientY - dy) + "px"; el.style.right = "auto"; };
      const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); };
      addEventListener("pointermove", mv); addEventListener("pointerup", up);
    });
    return el;
  }
  // ---------------------------------------------------------------- Scan background (the empty room, once)
  // One button: a big 5…1 countdown to walk out of the picture, ~3 s of frames (per-pixel median + the camera's noise
  // + its exposure), "Background saved ✓". Warns when someone was still in the picture, and later (engine read-out)
  // when the camera moved or the light changed a lot since — with a Re-scan right there.
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // segTrust auto-tune from the calibrate shot: how much the person model may fill what the key calls wall
  async function autoTune(afterScan) {
    const st = $("cpScanStat");
    let r = null;
    for (let i = 0; i < 16 && !r; i++) { const l = layer(); r = l && l.tuneTrust ? l.tuneTrust() : null; if (!r) await sleep(500); }
    if (!r) { if (!afterScan) st.textContent = "Auto-tune needs you in the picture with Background removal on — sit where you record and press it again."; return null; }
    P.state.params.segTrust = r.trust; persist(); post({ params: P.state.params }); render();
    st.textContent = `Cutout tuned: person-model trust ${r.trust.toFixed(2)}` + (r.holes > 0.05 ? ` (the key lost ${Math.round(r.holes * 100)} % inside you — a light shirt on a light wall — the model fills it)` : "") +
      (r.spill > 0.45 ? " (the model spilled onto the wall — trusting it less)" : "") + ".";
    return r;
  }
  async function scanBackground() {
    const l = layer(); if (!l) { say("The stage is not loaded yet", true); return; }
    if (P.scanning) return;
    P.scanning = true;
    if (!P.state.enabled) setEnabled(true);
    const st = $("cpScanStat"), cnt = $("cpCount"), warn = $("cpScanWarn"), btn = $("cpScan");
    warn.hidden = true; btn.disabled = true; cnt.hidden = false;
    try {
      for (let n = 5; n >= 1; n--) { cnt.textContent = String(n); st.textContent = "Step out of the picture…"; await sleep(1000); }
      cnt.textContent = "●"; st.textContent = "Scanning the empty room… stay out of the picture";
      const url = await l.calibrate(36, { median: true, spacingMs: 50, onProgress: (f) => { cnt.textContent = Math.round(f * 100) + " %"; } });
      const info = (l._L && l._L.calInfo) || {};
      if (l._L && l._L.calNoise) {
        const nb = await (await fetch(l._L.calNoise)).blob();
        await fetch("/live/presenter/plate-noise", { method: "POST", body: nb }).catch(() => null);
      }
      // which camera made the scan (every stage ignores it once another camera / size is on)
      await fetch("/live/presenter/plate-meta", { method: "POST", body: JSON.stringify({ cam: info.cam || {}, luma: info.luma || 0, at: Date.now() }) }).catch(() => null);
      const blob = await (await fetch(url)).blob();
      const r = await (await fetch("/live/presenter/plate", { method: "POST", body: blob })).json();
      const pr = prefs(); pr.presenter.scan = { at: Date.now(), luma: info.luma, noise: info.noise, person: info.person || 0 }; if (S().savePrefs) S().savePrefs();
      st.textContent = r.ok ? `Background saved ✓ — brightness ${Math.round((info.luma || 0) * 100)} %, camera noise ${((info.noise || 0) * 255).toFixed(1)} levels. Step back in.` : "Scanned for now (not saved: " + r.error + ")";
      btn.textContent = "Re-scan background";
      if (r.ok && P.state.params.cutout) setTimeout(() => autoTune(true), 3500);   // step back in → tune the cutout
      if ((info.personFrames || 0) > 3 || (info.person || 0) > 0.06) {
        warn.textContent = "⚠ Someone was still in the picture during the scan — the scan may contain them. Step fully out and Re-scan.";
        warn.hidden = false;
      } else if ((info.exposureDrift || 0) > 0.25) {
        warn.textContent = "⚠ The camera's exposure changed during the scan — Lock exposure, then Re-scan for the cleanest result.";
        warn.hidden = false;
      }
    } catch (e) { st.textContent = "Could not scan: " + e.message; }
    finally { cnt.hidden = true; btn.disabled = false; P.scanning = false; render(); }
  }
  async function forgetScan(quiet) {
    const r = await fetch("/live/presenter/plate/clear", { method: "POST" }).then((x) => x.json()).catch(() => ({ ok: false }));
    const l = layer(); if (l && l.setPlate) l.setPlate("");
    const pr = prefs(); delete pr.presenter.scan; if (S().savePrefs) S().savePrefs();
    if (!quiet) { $("cpScanStat").textContent = r.ok ? "Scan forgotten — the person model works on its own." : "Could not forget the scan"; $("cpScan").textContent = "Scan background (step out)"; $("cpScanWarn").hidden = true; }
    return r;
  }
  // ---------------------------------------------------------------- Reset: everything back to the out-of-the-box defaults
  // sliders and toggles, room / matte / model, the stored background scan, the exposure lock, the view, guides and
  // auto-frame, the camera size, and the look for the current layout (full → Blur background, corner → Corner bubble,
  // side → Blur background in the side panel). The camera chosen in Test camera is kept (it is not a cutout setting).
  async function resetAll(skipConfirm) {
    if (!skipConfirm && !(root.confirm ? root.confirm("Reset every camera & cutout setting to the defaults?\n\nLook and background, all sliders, the background scan, the exposure lock and the view go back to how they were out of the box.") : true)) return false;
    P.state.params = withProDefault({ cutout: false }); P.state.view = "cutout"; P.state.autoFrame = true; P.state.guides = false;
    const pr = prefs(); pr.presenter.quality = "720p";
    if (P.locked) { try { await lockExposure(false); } catch (_) {} }
    P.locked = false;
    await forgetScan(true);
    const l = layer(); if (l) l.guides(false);
    persist();
    await post({ params: P.state.params, view: "cutout", autoFrame: true });
    const ls0 = l && l.status ? l.status() : null;
    const lay = (ls0 && ls0.state && ls0.state.layout) || (P.spec && P.spec.layout) || "full";
    const look = lay === "corner" ? "corner-bubble" : lay === "off" ? null : "blur-room";
    if (look) switchTo({ look, layout: lay }, "Reset — " + (look === "blur-room" ? "Blur background" : "Corner bubble"));
    $("cpScanStat").textContent = "Reset ✓ — every camera setting is back to its default (background scan forgotten).";
    $("cpScan").textContent = "Scan background (step out)"; $("cpScanWarn").hidden = true;
    if (!P.raw) { releaseStream(); if (P.state.enabled) ensureStream().then(() => post({ enabled: true, params: P.state.params, view: "cutout", autoFrame: true })).catch(() => {}); }
    render(); previewRefresh();
    return true;
  }
  async function calibrate() {
    const l = layer(); if (!l) { say("The stage is not loaded yet", true); return; }
    if (!P.state.enabled) setEnabled(true);
    const st = $("cpCalStat");
    for (let n = 3; n >= 1; n--) { st.textContent = `Step out of the picture… ${n}`; await new Promise((r) => setTimeout(r, 1000)); }
    st.textContent = "Reading the empty room…";
    try {
      const url = await l.calibrate(24);
      const info = (l._L && l._L.calInfo) || {};
      // the noise map first: the plate's save tells every stage to reload the plate, and it looks for the noise beside it
      if (l._L && l._L.calNoise) {
        const nb = await (await fetch(l._L.calNoise)).blob();
        await fetch("/live/presenter/plate-noise", { method: "POST", body: nb }).catch(() => null);
      }
      // which camera made the scan (every stage ignores it once another camera / size is on)
      await fetch("/live/presenter/plate-meta", { method: "POST", body: JSON.stringify({ cam: info.cam || {}, luma: info.luma || 0, at: Date.now() }) }).catch(() => null);
      const blob = await (await fetch(url)).blob();
      const r = await (await fetch("/live/presenter/plate", { method: "POST", body: blob })).json();
      const what = info.dark ? `dark room (brightness ${Math.round((info.luma || 0) * 100)} %, camera noise ${((info.noise || 0) * 255).toFixed(1)} levels)` : "wall";
      st.textContent = r.ok ? `✓ Room calibrated — ${what} — saved with this project. Step back in.` : "Calibrated for now (not saved: " + r.error + ")";
    } catch (e) { st.textContent = "Could not calibrate: " + e.message; }
  }
  // ---------------------------------------------------------------- Smart camera + Smart look (natural camera)
  // Smart camera (smart-camera.js): this panel is the operator — it hears the voice (the Studio's mic meter), sees the
  // hands (a small motion read of the camera), follows the beats, decides the moves and posts each one to every stage
  // page (/live/presenter/set {smart}); a recording take logs them ({t, smartZoom, smartEase}) and Export replays them.
  const SC = { cam: null, timer: 0, seq: Date.now(), beat: 0, motion: null, video: null, last: null };
  const LOOK_TOGGLE = { even: [0.45, 0], skin: [0.5, 0], denoise: [-1, 0], warm: [0.6, 0], stabilize: [true, false] };
  const lookDefaults = () => (root.KhSmartLook ? root.KhSmartLook.LOOK_DEFAULTS : { on: true, even: 0.45, skin: 0.5, warm: 0, denoise: -1, vignette: 0.4, shadow: 0.6, stabilize: true });
  function lookCfg() { return Object.assign({}, lookDefaults(), P.state.params.look || {}); }
  function setLook(change, soon) {
    P.state.params.look = Object.assign({}, P.state.params.look || {}, change); persist();
    if (soon) sendSoon({ params: P.state.params }, 80); else post({ params: P.state.params });
    renderSmart();
  }
  // ---------------------------------------------------------------- Pro camera (smart-look.js proLook = pro_camera.pro_look)
  const proStrength = () => { const v = +lookCfg().pro; return v > 0 ? v : (root.KhSmartLook ? root.KhSmartLook.PRO_STRENGTH : 0.7); };
  function proPreset(s) { const lk = lookCfg(); return root.KhSmartLook ? root.KhSmartLook.proLook(s, lk.wash, +lk.grain > 0, lk.washSide) : null; }
  function applyPro(s, announce, soon) {
    const pr = proPreset(s); if (!pr) return;
    // keep the grade the user picked; from off (or never picked) the default grade (Natural, as at boot)
    { const g = lookCfg().grade; pr.look.grade = g && g !== "off" ? g : (root.KhSmartLook.PRO_DEFAULT_GRADE || "natural"); }
    P.state.params.look = Object.assign({}, P.state.params.look || {}, pr.look); persist();
    if (announce) setSmartCam(pr.smartCam);
    if (soon) sendSoon({ params: P.state.params }, 80); else post({ params: P.state.params });
    if (announce) say("Pro camera on — strength " + s.toFixed(2));
    renderSmart();
  }
  // Pro camera is ON by default (KhSmartLook.proDefault at boot and on Reset); off is explicit (look.pro = 0) and sticks
  const proIsOn = () => (root.KhSmartLook && root.KhSmartLook.proOn ? root.KhSmartLook.proOn(lookCfg()) : +lookCfg().pro > 0);
  function withProDefault(params) { return root.KhSmartLook && root.KhSmartLook.proDefault ? root.KhSmartLook.proDefault(params) : params; }
  function setPro(on) {
    if (on) applyPro(proStrength(), true);
    else { setLook(Object.assign({}, root.KhSmartLook ? root.KhSmartLook.PRO_OFF : { pro: 0 })); say("Pro camera off"); }
    proBadge();
  }
  // the always-visible indicator while the natural camera is on: "🎬 Pro camera: On" — one click turns it off (or on)
  function proBadge() {
    const d = root.document; if (!d || !d.body) return null;
    let b = d.getElementById("khProBadge");
    if (!b) {
      b = d.createElement("button"); b.type = "button"; b.id = "khProBadge";
      b.style.cssText = "position:fixed;left:12px;bottom:12px;z-index:2147483000;padding:4px 10px;border-radius:14px;border:1px solid rgba(255,255,255,.25);background:rgba(20,20,24,.82);color:#fff;font:600 12px system-ui,sans-serif;cursor:pointer";
      b.onclick = () => setPro(!proIsOn());
      d.body.appendChild(b);
    }
    const on = proIsOn();
    b.textContent = on ? "🎬 Pro camera: On ✕" : "🎬 Pro camera: Off";
    b.title = on ? "Pro camera look is on for this recording — click to turn it off" : "Pro camera look is off — click to turn it back on";
    b.dataset.on = on ? "1" : "0";
    b.hidden = !(P.state.enabled && P.state.params.cutout !== true);
    if (P.el && $("cpPro")) $("cpPro").textContent = on ? "🎬 Pro camera: On" : "🎬 Pro camera: Off";
    return b;
  }
  // one part on (at the preset's value for the current strength) or off
  function proPart(part, on) {
    const pl = (proPreset(proStrength()) || { look: {} }).look;
    const keys = { clean: ["tdn", "sharpen", "deband"], polish: ["subject", "edge", "roll", "split"], follow: ["follow", "zoomCap"], grain: ["grain"] }[part] || [];
    const ch = {};
    for (const k of keys) ch[k] = on ? (k === "grain" ? Math.round(0.015 * proStrength() * 1000) / 1000 || 0.01 : pl[k]) : (typeof pl[k] === "boolean" ? false : 0);
    return ch;
  }
  function smartCfg() { const s = P.state.params.smartCam || {}; return { on: s.on === true, intensity: ["calm", "dynamic", "viral"].includes(s.intensity) ? s.intensity : "dynamic" }; }
  function setSmartCam(change) {
    P.state.params.smartCam = Object.assign(smartCfg(), change); persist(); post({ params: P.state.params });
    if (SC.cam) SC.cam.setIntensity(smartCfg().intensity);
    smartSync(); renderSmart();
  }
  // runs only for the natural camera (Background removal off), camera on, switch on
  const smartWanted = () => smartCfg().on && P.state.enabled && P.state.params.cutout !== true && !!root.KhSmartCamera;
  function beatTexts() { const st = S(); try { return st.beatTexts ? st.beatTexts() : []; } catch (_) { return []; } }
  function smartCam() {
    if (!SC.cam && root.KhSmartCamera) { SC.cam = new root.KhSmartCamera({ intensity: smartCfg().intensity }); SC.cam.setBeats(beatTexts()); }
    return SC.cam;
  }
  function emitMove(m) {
    if (!m) return null;
    SC.seq += 1; SC.last = m;
    post({ smart: { seq: SC.seq, zoom: m.zoom, ease: m.ease, reason: m.reason } });
    if (P.raw) P.raw.log.push({ t: +P.raw.clock().toFixed(3), smartZoom: m.zoom, smartEase: m.ease, smartWhy: m.reason });
    const s = P.el && $("cpSmartStat"); if (s) s.textContent = smartLine();
    return m;
  }
  function smartLine() {
    const c = smartCfg(), z = SC.cam ? SC.cam.zoom : 1, why = SC.last ? { hook: "hook", date: "date", key: "key line", sentence: "sentence", hands: "hands moving", wide: "wide", manual: "Alt+Z", "manual-out": "Alt+Z", off: "off" }[SC.last.reason] || SC.last.reason : "";
    if (P.state.params.cutout === true) return "Smart camera works with the natural camera (Background removal off).";
    return (SC.timer ? `${c.intensity[0].toUpperCase() + c.intensity.slice(1)} · zoom ${z.toFixed(2)}×${why ? " (" + why + ")" : ""}` : c.on ? "Waiting for the camera…" : "Off") + " — Alt+Z punches in by hand.";
  }
  function smartTick() {
    const cam = smartCam(); if (!cam) return;
    const t = performance.now() / 1000, beat = +S().beat || 0;
    if (beat && beat !== SC.beat) { if (!cam.beats.length) cam.setBeats(beatTexts()); SC.beat = beat; emitMove(cam.onBeat(beat, t)); }
    if (!SC.video && P.stream) { const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.srcObject = P.stream; v.play().catch(() => {}); SC.video = v; }
    if (SC.video && P.stream && SC.video.srcObject !== P.stream) { SC.video.srcObject = P.stream; SC.video.play().catch(() => {}); }
    if (!SC.motion) SC.motion = new root.KhSmartCamera.MotionMeter();
    const motion = SC.video ? SC.motion.update(SC.video, performance.now()) : 0;
    const m = S().meter, voice = m && m.voiceDb != null && performance.now() - (m.last || 0) < 1000 ? m.voiceDb : -120;
    emitMove(cam.update(t, voice, motion));
  }
  function smartSync() {
    if (smartWanted() && !SC.timer) {
      const cam = smartCam(); if (cam) { cam.setIntensity(smartCfg().intensity); cam.setBeats(beatTexts()); SC.beat = +S().beat || 0; }
      SC.timer = setInterval(smartTick, 100);
    } else if (!smartWanted() && SC.timer) {
      clearInterval(SC.timer); SC.timer = 0;
      if (SC.video) { SC.video.srcObject = null; SC.video = null; } SC.motion = null;
      if (SC.cam && SC.cam.zoom > 1.001) { SC.cam.manual = false; emitMove(SC.cam._move(performance.now() / 1000, 1, 0.3, "off")); }
    }
  }
  // Alt+Z: punch in now (again: back out) — works with Smart camera off too (natural camera)
  function punchIn() {
    if (P.state.params.cutout === true) { say("Alt+Z punch-in works with the natural camera (Background removal off)", "warn"); return null; }
    if (!P.state.enabled) setEnabled(true);
    const cam = smartCam(); if (!cam) return null;
    const m = emitMove(cam.punch(performance.now() / 1000));
    if (m) say(m.zoom > 1 ? `Punch in ${m.zoom.toFixed(2)}× (Alt+Z again: back out)` : "Back out (wide)");
    renderSmart();
    return m;
  }
  function renderSmart() {
    if (!P.el || !$("cpSmartCam")) return;
    const c = smartCfg(), lk = lookCfg(), nat = P.state.params.cutout !== true;
    $("cpSmartCam").checked = c.on; $("cpSmartCam").disabled = !nat;
    P.el.querySelectorAll("[data-smart]").forEach((b) => b.classList.toggle("on", c.intensity === b.dataset.smart));
    $("cpSmartStat").textContent = smartLine();
    $("cpLookOn").checked = !!lk.on; $("cpLookOn").disabled = !nat; $("cpLookOpts").hidden = !nat;
    P.el.querySelectorAll("[data-look-t]").forEach((x) => { x.disabled = !lk.on; });   // they refine Smart look
    P.el.querySelectorAll("[data-look-t]").forEach((x) => { const k = x.dataset.lookT; x.checked = k === "stabilize" ? !!lk.stabilize : k === "denoise" ? +lk.denoise !== 0 : +lk[k] > 0; });
    P.el.querySelectorAll("[data-look-s]").forEach((r) => { const k = r.dataset.lookS; r.value = +lk[k] || 0; P.el.querySelector(`[data-look-o="${k}"]`).textContent = (+lk[k] || 0).toFixed(2); });
    if ($("cpPro")) {
      const s = proStrength();
      $("cpPro").classList.toggle("on", +lk.pro > 0); $("cpPro").textContent = +lk.pro > 0 ? "🎬 Pro camera: On" : "🎬 Pro camera: Off"; $("cpProS").value = s; $("cpProV").textContent = s.toFixed(2);
      P.el.querySelectorAll("[data-look-sel]").forEach((x) => { x.value = String(lk[x.dataset.lookSel]); x.disabled = !lk.on; });
      const part = { clean: +lk.tdn > 0 || +lk.sharpen > 0 || +lk.deband > 0, polish: +lk.subject > 0 || +lk.edge > 0 || +lk.roll > 0 || +lk.split > 0, follow: !!lk.follow, grain: +lk.grain > 0 };
      P.el.querySelectorAll("[data-pro-t]").forEach((x) => { x.checked = !!part[x.dataset.proT]; x.disabled = !lk.on; });
      const vh = P.camInfo && P.camInfo.h, SL = root.KhSmartLook;
      $("cpProStat").textContent = vh && SL && SL.lowResWarning(vh) ? `Camera sends ${vh}p: zoom is capped to stay sharp (Iriun: set 1080p or higher, rear camera, USB).` : "No background removal — your real room, polished. Each part is its own switch.";
    }
  }

  // ---------------------------------------------------------------- camera crop (natural camera and cutout alike)
  const PCo = () => root.PresenterCore;
  function crop() { return PCo().normalizeCrop(P.state.params.crop || "wide"); }
  function setCrop(c, soon) {
    P.state.params.crop = PCo().normalizeCrop(c); persist();
    if (P.raw) P.raw.log.push({ t: +P.raw.clock().toFixed(3), crop: P.state.params.crop });
    if (soon) sendSoon({ params: P.state.params }, 60); else post({ params: P.state.params });
    renderCrop();
  }
  // the window the camera fills in the current layout → the crop box's aspect on the preview
  function cropWin() { const l = layer(), st = (l && l.status().state) || P.spec || {}; return PCo().cameraWindow(st); }
  function renderCrop() {
    if (!P.el) return;
    const c = crop(), v = $("cpCropVideo"), box = $("cpCropBox");
    P.el.querySelectorAll("[data-crop]").forEach((b) => b.classList.toggle("on", c.preset === b.dataset.crop));
    $("cpZoom").value = c.zoom; $("cpZoomV").textContent = c.zoom.toFixed(2) + "×";
    $("cpCutout").checked = P.state.params.cutout === true;
    box.classList.toggle("mirror", !!P.state.params.mirror);
    if (P.stream && v.srcObject !== P.stream) { v.srcObject = P.stream; v.play().catch(() => {}); }
    const vw = v.videoWidth || 1280, vh = v.videoHeight || 720, win = cropWin();
    if (v.videoHeight) P.camInfo = { w: v.videoWidth, h: v.videoHeight };   // Pro camera: the low-resolution hint
    box.style.aspectRatio = vw + " / " + vh;
    const s = PCo().cropSource(c, vw, vh, win[2] / win[3]), r = $("cpCropRect");
    Object.assign(r.style, { left: (s.x / vw) * 100 + "%", top: (s.y / vh) * 100 + "%", width: (s.w / vw) * 100 + "%", height: (s.h / vh) * 100 + "%" });
    const sharp = vh / c.zoom;
    $("cpCropStat").textContent = `${c.preset === "custom" ? "Custom" : c.preset[0].toUpperCase() + c.preset.slice(1)} · ${Math.round(s.w)}×${Math.round(s.h)} of the ${vw}×${vh} camera` +
      (sharp < 540 ? " — soft: switch on Camera 1080p (Advanced) or zoom out" : "") + ". Drag the box; the export crops the full-resolution recording the same way.";
  }
  function cropDrag() {
    const box = $("cpCropBox"), r = $("cpCropRect");
    r.addEventListener("pointerdown", (e) => {
      e.preventDefault(); r.setPointerCapture(e.pointerId);
      const b = box.getBoundingClientRect(), c0 = crop(), x0 = e.clientX, y0 = e.clientY;
      const mv = (ev) => setCrop({ preset: "custom", zoom: c0.zoom, cx: c0.cx + (ev.clientX - x0) / b.width, cy: c0.cy + (ev.clientY - y0) / b.height }, true);
      const up = () => { r.removeEventListener("pointermove", mv); r.removeEventListener("pointerup", up); };
      r.addEventListener("pointermove", mv); r.addEventListener("pointerup", up);
    });
    box.addEventListener("wheel", (e) => { e.preventDefault(); const c = crop(); setCrop({ preset: "custom", zoom: c.zoom * (e.deltaY < 0 ? 1.06 : 1 / 1.06), cx: c.cx, cy: c.cy }, true); }, { passive: false });
  }
  async function cropTakes() {
    const st = $("cpCropStat");
    st.textContent = "Applying the crop to the earlier takes…";
    try {
      const r = await (await fetch("/live/presenter/crop-takes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ crop: crop(), cutout: P.state.params.cutout === true }) })).json();
      st.textContent = r.ok ? (r.takes.length ? `✓ ${r.takes.length} earlier take${r.takes.length === 1 ? "" : "s"} will be cropped like this on Export (originals kept as .presenter.orig.json).` : "No earlier takes with a raw camera in this video's recordings.") : "Could not apply: " + r.error;
    } catch (e) { st.textContent = "Could not apply: " + e.message; }
  }
  function render() {
    if (!P.el) return;
    renderCrop();
    const el = P.el, l = layer(), ls = l ? l.status() : null, st = (ls && ls.state) || {};
    $("cpOn").checked = P.state.enabled;
    el.querySelectorAll("[data-look]").forEach((b) => b.classList.toggle("on", P.state.enabled && st.look === b.dataset.look));
    el.querySelectorAll("[data-layout]").forEach((b) => b.classList.toggle("on", (P.state.enabled ? st.layout : "off") === b.dataset.layout));
    el.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("on", P.state.view === b.dataset.view));
    $("cpGuides").classList.toggle("on", !!P.state.guides); $("cpAuto").classList.toggle("on", !!P.state.autoFrame); $("cpLock").classList.toggle("on", !!P.locked);
    const lay = st.layout || "corner", pos = st.pos;
    const opts = lay === "corner" ? [["tl", "↖"], ["tr", "↗"], ["bl", "↙"], ["br", "↘"]] : lay === "off" ? [] : [["left", "Left"], ["center", "Centre"], ["right", "Right"]];
    $("cpPos").innerHTML = opts.map(([v, n]) => `<button type="button" class="chip${pos === v ? " on" : ""}" data-pos="${v}">${n}</button>`).join("");
    $("cpPos").querySelectorAll("[data-pos]").forEach((b) => (b.onclick = () => switchTo(Object.assign({}, P.spec, { pos: b.dataset.pos }))));
    $("cpSizeRow").hidden = lay !== "corner"; $("cpSize").value = st.size || 0.24; $("cpSizeV").textContent = Math.round((st.size || 0.24) * 100) + "%";
    el.querySelectorAll("[data-p]").forEach((r) => {
      const k = r.dataset.p, v = P.state.params[k];
      const lv = ls && root.PresenterCore && l ? null : null; void lv;
      if (v != null) r.value = v;
      el.querySelector(`[data-o="${k}"]`).textContent = v != null ? (+v).toFixed(2) : "look";
    });
    renderSmart();
    $("cpMirror").checked = !!P.state.params.mirror; $("cpHd").checked = camCfg().height >= 1080;
    // the new controls: the look's own value until moved
    const lk = root.PresenterCore && st.look ? (() => { try { return root.PresenterCore.resolveLook(st.look); } catch (_) { return null; } })() : null;
    const room = (lk && lk.room) || {}, pol = (lk && lk.polish) || {}, mat = (lk && lk.matte) || {};
    const own = { bgBlur: room.blur != null ? room.blur : 0.6, bgDim: room.dim != null ? room.dim : 0.45, bgDesat: room.desat != null ? room.desat : 0.55,
      polish: pol.strength != null ? pol.strength : 0.6, mlTemporal: mat.temporal != null ? mat.temporal : 0.5, edgeSoft: 0.5, plateFuse: mat.plateFuse != null ? mat.plateFuse : 1 };
    el.querySelectorAll("[data-q]").forEach((r) => { const k = r.dataset.q, v = P.state.params[k]; r.value = v != null ? v : own[k]; el.querySelector(`[data-qo="${k}"]`).textContent = (+(v != null ? v : own[k])).toFixed(2); });
    const bgk = root.PresenterCore ? root.PresenterCore.parseBg(st.bg) || {} : {};
    $("cpRoomBg").hidden = !(P.state.enabled && bgk.kind === "room");
    el.querySelectorAll('[data-q="bgDim"],[data-q="bgDesat"]').forEach((r) => { r.closest("label").hidden = bgk.ref !== "dim"; });
    $("cpPolish").checked = P.state.params.polishOn != null ? !!P.state.params.polishOn : pol.on !== false;
    $("cpMatte").value = P.state.params.matte === "key" ? "key" : ""; $("cpModel").value = P.state.params.segModel || ""; $("cpExport").value = P.state.params.exportEngine || "";
    const sc = ls && ls.room && ls.room.scan;
    if (ls && ((sc && sc.stale) || ls.scanStale) && ls.plate && !P.scanning) { const why = ls.scanWhy || (sc && sc.reason) || ""; $("cpScanWarn").textContent = `⚠ Background scan out of date — re-scan${why ? " (" + why + ")" : ""}. It is ignored until then; the person model works on its own.`; $("cpScanWarn").hidden = false; }
    if (!P.scanning) $("cpScan").textContent = ls && ls.plate ? "Re-scan background" : "Scan background (step out)";
    // the person model finds nobody (model still loading, stepped out, turned away): the plain camera is shown instead
    // of an empty frame — say so, once, under the scan row
    if (ls && ls.noPerson && P.state.enabled && !P.scanning && $("cpScanWarn").hidden) { $("cpScanWarn").textContent = "No person found in the picture — showing the plain camera until you are back in frame."; $("cpScanWarn").hidden = false; $("cpScanWarn").dataset.np = "1"; }
    else if (ls && !ls.noPerson && $("cpScanWarn").dataset.np === "1") { $("cpScanWarn").hidden = true; delete $("cpScanWarn").dataset.np; }
    // Room: the chosen mode, the dark-room sliders, and what the engine measures right now
    const rm = P.state.params.room || "auto";
    el.querySelectorAll("[data-room]").forEach((b) => { b.classList.toggle("on", rm === b.dataset.room); b.setAttribute("aria-checked", rm === b.dataset.room ? "true" : "false"); });
    const sv = P.state.params.sensitivity != null ? +P.state.params.sensitivity : 1, dv = P.state.params.denoise != null ? +P.state.params.denoise : 0.8;
    $("cpSens").value = sv; $("cpSensV").textContent = sv.toFixed(2); $("cpDen").value = dv; $("cpDenV").textContent = dv.toFixed(2);
    $("cpLift").value = P.state.params.lowlight || "auto";
    $("cpRoomStat").textContent = roomText(ls);
    const stat = $("cpStat"), prob = problem(l, ls);
    $("cpErr").hidden = !prob;
    if (prob) {
      $("cpErrT").textContent = prob.title; $("cpErrM").textContent = prob.message; $("cpRetry").hidden = !prob.retry;
      const fx = $("cpFix"); fx.hidden = !prob.fix; el.dataset.cause = prob.cause || prob.code || "";
      if (prob.fix) { fx.textContent = prob.fix.label; fx.dataset.act = prob.fix.act; fx.disabled = !!prob.fix.disabled; }
    } else el.dataset.cause = "";
    $("cpErrTest").hidden = !!P.test;
    if (P.state.enabled && !ls) stat.textContent = prob ? "⚠ " + prob.title : "Waiting for the stage preview…";
    else if (!P.state.enabled) stat.textContent = "Off — nothing runs while it is off.";
    else if (ls) stat.textContent = (ls.error ? "⚠ " + ls.error + " · " : "") + `${lay} · ${ls.fps || 0} fps · ${ls.ms} ms a frame · person model ${ls.model === "on" && ls.segModel ? ({ multiclass: "Best", square: "Balanced", landscape: "Fast" }[ls.segModel] || ls.segModel) + (ls.segGpu === "GPU" ? " (GPU)" : "") + (ls.detail ? " + hand detail" : "") : ls.model}${ls.segMs ? " " + ls.segMs + " ms" + (ls.segSteps ? " (" + ["copy", "wait", "prep", "model", "post", "face", "detail", "draw"].filter((k) => ls.segSteps[k] >= 0.5).map((k) => k + " " + Math.round(ls.segSteps[k])).join(" · ") + ")" : "") : ""}${ls.detailOff ? " · hand detail off (slow)" : ""}${ls.latency ? " · camera→picture " + ls.latency + " ms" : ""}${ls.lagMode ? " (slow computer: newest frame, last mask)" : ""}${ls.segDown ? " · " + ls.segDown + " → Balanced" : ""}${ls.plate ? (ls.scanStale ? " · background scan out of date — re-scan" : " · room calibrated") : " · room learned from the picture"}${ls.low ? " · low power" : ""}${P.raw ? " · ● recording raw camera" : ""}`;
  }
  // one line on the room the engine is keying against: which key, how dark, how noisy, the exposure it is following,
  // and the one thing that would help most
  function roomText(ls) {
    const r = ls && ls.room;
    if (!r) return "";
    const dark = r.active === "dark", bits = [];
    bits.push(dark ? "Dark-room key" + (r.mode === "dark" && (P.state.params.room || "auto") === "auto" ? " (auto: " + (r.reason || "dim picture") + ")" : "") : "White-wall key");
    if (r.luma != null) bits.push(`brightness ${Math.round(r.luma * 100)} %`);
    if (dark && r.s0) bits.push(`camera noise ${(r.s0 * 255 * 0.6).toFixed(1)} levels`);
    if (dark && r.gains) { const g = (r.gains[0] + r.gains[1] + r.gains[2]) / 3; if (Math.abs(g - 1) > 0.08) bits.push(`exposure followed ${g > 1 ? "+" : ""}${(Math.log2(g)).toFixed(1)} EV`); }
    if (ls.lift && ls.lift.lifted) bits.push("person model sees a lifted copy");
    let tip = "";
    if (dark && !ls.plate) tip = "Tip: Calibrate room (step out for 3 s) — it measures this camera's noise and makes the cut much cleaner.";
    else if (dark && r.luma != null && r.luma < 0.05) tip = "Very dark: a little light on your face (the monitor, a dim lamp behind the camera) helps more than any setting.";
    else if (dark && r.s0 > 0.05) tip = "Very noisy picture: Lock exposure, or raise Denoise.";
    return bits.join(" · ") + (tip ? " — " + tip : "");
  }
  // why the presenter cannot be seen right now (null = nothing wrong): the camera failed, or the stage preview — where the
  // cutout is drawn — is not running / not on screen. Shown as a red box at the top of the panel, never a silent blank
  // stage; `fix` is a one-click button in that box that does the fix itself (Turn visuals on, Resume app, …).
  // The stage is checked in the order the Studio unloads it: Upload-only mode, View → Visuals off, an unloaded frame,
  // a frame still loading (8 s from when ITS current page started loading — never from an earlier, unloaded page).
  function stageCause() {
    const p = prefs(), f = $("stageFrame"), src = (f && f.getAttribute("src")) || "";
    if (root.KhPower && root.KhPower.on) return "paused";
    if (p.visualsOff) return "visuals-off";
    if (!f || !src || src === "about:blank") return "unloaded";
    if (layer()) return p.layout === "prompter" ? "hidden" : "ok";
    return "loading";
  }
  function frameLoaded() {
    try { const d = $("stageFrame").contentDocument; return !!d && d.readyState === "complete" && d.location.href !== "about:blank"; } catch (_) { return false; }
  }
  function stageProblem() {
    const cause = stageCause(), rec = !!(S().rec || S().countingDown);
    if (cause !== "loading") { P.waitSince = 0; P.waitSrc = ""; }
    if (cause === "paused") return { cause, title: "The Studio is paused (Upload-only mode)", message: "Upload-only mode unloads the stage, and your cutout is drawn inside it. Resume the app to see yourself.", fix: { act: "resume", label: "Resume app" } };
    if (cause === "visuals-off") {
      const proj = S().projView && S().projView() ? " for this project" : "";
      return { cause, title: "Visuals are off", message: `View → Visuals off (save battery) is ticked${proj} — it is also in Preferences → Prompter. With visuals off the stage is not drawn, so there is nowhere to put you.` + (rec ? " Stop the recording first, then turn visuals on." : " One click turns them back on:"),
        fix: { act: "visualsOn", label: "Turn visuals on", disabled: rec } };
    }
    if (cause === "unloaded") return { cause, title: "The stage preview is not running", message: "The stage page is not loaded, and your cutout is drawn inside it.", fix: { act: "restartStage", label: "Start stage preview" } };
    if (cause === "hidden") return { cause, title: "The stage is hidden", message: "View → Prompter only hides the stage, so your cutout is drawn where you cannot see it.", fix: { act: "showStage", label: "Show the stage" } };
    if (cause === "loading") {
      const src = $("stageFrame").getAttribute("src") + "#" + (S().stageLoads || 0);
      if (P.waitSrc !== src) { P.waitSrc = src; P.waitSince = Date.now(); }
      if (Date.now() - P.waitSince > 8000) {
        return frameLoaded()
          ? { cause: "no-layer", title: "The stage loaded without the presenter", message: "The stage page is up, but its presenter part did not start (a script failed to load). Reload the stage preview.", fix: { act: "restartStage", label: "Reload stage preview" } }
          : { cause: "slow", title: "The stage preview did not start", message: "The stage page has not finished loading after 8 seconds, so the cutout cannot be drawn yet. Test camera → Cutout shows the cutout here meanwhile.", fix: { act: "restartStage", label: "Reload stage preview" } };
      }
    }
    return null;
  }
  function problem(l, ls) {
    if (P.camError && (P.state.enabled || P.test)) return P.state.enabled ? Object.assign({ retry: true }, P.camError) : P.camError;
    if (!P.state.enabled) return P.test ? stageProblem() : null;
    if (ls && ls.cameraError) return Object.assign({ retry: true }, ls.cameraError);
    const sp = stageProblem();
    if (sp) return sp;
    if (ls && ls.error && !ls.cameraError) return { title: "Presenter problem", message: ls.error, retry: true };
    return null;
  }
  // the red box's one-click fix; then wait for the stage's presenter and hand it the current state (look, layout, view)
  async function runFix(act) {
    const s = S();
    if (act === "resume") { if (root.KhPower) root.KhPower.exit(); }
    else if (act === "visualsOn") { if (s.setVisualsOff) s.setVisualsOff(false); }
    else if (act === "restartStage") { if (s.restartStage) s.restartStage(); }
    else if (act === "showStage") { if (s.setLayout) s.setLayout("side"); }
    P.waitSince = 0; P.waitSrc = "";
    render();
    if (stageCause() === "visuals-off" || stageCause() === "paused") return false; // refused (recording)
    if (!P.state.enabled) setEnabled(true);
    const t0 = Date.now();
    while (!layer() && Date.now() - t0 < 30000) await new Promise((r) => setTimeout(r, 250));
    if (!layer()) { render(); return false; }
    await ensureStream().catch(() => null);
    await post({ enabled: true, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame, spec: P.spec });
    render();
    return true;
  }
  async function retryCamera() {
    P.camError = null; render();
    try { await ensureStream(); } catch (_) { return; }
    const l = layer(); if (l && l.restartCamera) await l.restartCamera().catch(() => {});
    if (P.state.enabled) post({ enabled: true, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame });
    render();
  }

  // ---------------------------------------------------------------- Test camera (Alt+9)
  function fmtInfo(s, measured, label) {
    const parts = [];
    if (label) parts.push(label);
    if (s.width && s.height) parts.push(`${s.width}×${s.height}`);
    if (s.frameRate) parts.push(`${Math.round(s.frameRate)} fps asked`);
    if (measured != null) parts.push(`${measured} fps measured`);
    return parts.join(" · ") || "—";
  }
  async function listCameras() {
    let devs = [];
    try { devs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput"); } catch (_) { devs = []; }
    return devs;
  }
  async function fillPicker(cur) {
    const devs = await listCameras(), sel = $("cpTestDev");
    sel.innerHTML = devs.length ? devs.map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || "Camera " + (i + 1))}</option>`).join("") : `<option value="">No camera found</option>`;
    sel.disabled = !devs.length;
    if (cur && devs.some((d) => d.deviceId === cur)) sel.value = cur;
    return devs;
  }
  function testMsg(t, cls) { const m = $("cpTestMsg"); m.textContent = t; m.className = "stat" + (cls ? " " + cls : ""); }
  async function runTest() {
    const v = $("cpTestVideo"), myRun = (P.testRun = (P.testRun || 0) + 1);
    testMsg("Opening the camera…"); $("cpTestInfo").textContent = "—";
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { P.camError = errInfo({ name: "NotSupportedError", message: "no mediaDevices" }); testMsg(P.camError.title + " — " + P.camError.message, "bad"); render(); return; }
    const before = await listCameras();
    if (!before.length) { P.camError = errInfo({ name: "NotFoundError", message: "no camera" }); testMsg(P.camError.title + " — " + P.camError.message, "bad"); await fillPicker(""); render(); return; }
    let s;
    try { s = await ensureStream(); }
    catch (e) { const i = errInfo(e); testMsg(i.title + " — " + i.message, "bad"); await fillPicker(prefs().camDev || ""); render(); return; }
    if (myRun !== P.testRun || !P.test) return;
    const t = s.getVideoTracks()[0], st = (t && t.getSettings()) || {};
    await fillPicker(st.deviceId || prefs().camDev || "");
    v.srcObject = s; await v.play().catch(() => {});
    $("cpTestInfo").textContent = fmtInfo(st, null, t && t.label);
    testMsg("✓ Camera works — this is exactly what the cutout gets.", "ok");
    // the frame rate actually delivered: counted from the FIRST frame (P9 — counting from play() took the camera's
    // start-up half second in and read "9 fps measured" on a 28 fps camera), over 2 s of the camera's own frames
    let n = 0, t0 = 0, tl = 0, f0 = -1, fl = -1;
    const count = (now, meta) => {
      if (!P.test || myRun !== P.testRun) return;
      const t = performance.now();
      if (!t0) { t0 = t; f0 = meta && meta.presentedFrames != null ? meta.presentedFrames : -1; } else { n += 1; tl = t; fl = meta && meta.presentedFrames != null ? meta.presentedFrames : -1; }
      if (!t0 || t - t0 < 2000) (v.requestVideoFrameCallback ? v.requestVideoFrameCallback(count) : requestAnimationFrame(count)); else done();
    };
    const done = () => {
      const frames = f0 >= 0 && fl > f0 ? fl - f0 : n;
      const fps = Math.round(frames / Math.max(0.001, (tl - t0) / 1000));
      $("cpTestInfo").textContent = fmtInfo(Object.assign({}, st, { width: v.videoWidth || st.width, height: v.videoHeight || st.height }), fps, t && t.label);
      if (!v.videoWidth) testMsg("The camera opened but sends no picture — it may be covered, switched off, or held by another app. Press Retry.", "bad");
    };
    if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(count); else requestAnimationFrame(count);
    render();
  }
  async function pickCamera(id) {
    if (P.raw) { testMsg("Recording — the camera changes after this take.", "bad"); return; }
    P.camError = null;
    const o = $("cpTestDev").selectedOptions && $("cpTestDev").selectedOptions[0];
    await useDevice(id || "", o && !/^Camera \d+$/.test(o.textContent) ? o.textContent : "");
    await runTest();
    const l = layer(); if (l && l.restartCamera && P.state.enabled) await l.restartCamera().catch(() => {});
  }
  function openTest() {
    open(); P.test = true; $("cpTest").hidden = false; $("cpTestBtn").classList.add("on");
    $("cpTest").scrollIntoView && $("cpTest").scrollIntoView({ block: "nearest" });
    return runTest();
  }
  function closeTest() {
    P.test = false; P.testRun = (P.testRun || 0) + 1;
    if (!P.el) return;
    $("cpTest").hidden = true; $("cpTestBtn").classList.remove("on");
    if (PV.mode !== "raw") previewMode("raw");
    const v = $("cpTestVideo"); v.srcObject = null;
    if (!P.state.enabled) setTimeout(() => { if (!P.test && !P.state.enabled) releaseStream(); }, 500);
    render();
  }
  // ---------------------------------------------------------------- Test camera → Cutout / Matte preview
  // The same GPU cutout as the stage (cutout-gl.js, the selected look's key + grade, your slider offsets, the calibrated
  // wall, the person model when it loads), run on the Test camera feed inside the panel — so the cut can be judged even
  // with visuals off or the stage still loading. Runs only while this preview is shown; Raw feed stops it.
  const PV = { mode: "raw", eng: null, raf: 0, seg: null, segTried: false, key: "", setMeta: {}, plate: "", busy: false, last: 0, frames: 0 };
  const SCRIPTS = {};
  function loadScript(src) {
    if (!SCRIPTS[src]) SCRIPTS[src] = new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = () => { delete SCRIPTS[src]; rej(new Error("could not load " + src)); }; document.head.appendChild(s); });
    return SCRIPTS[src];
  }
  function currentLookId() {
    const l = layer(), st = l && l.status().state;
    return (P.spec && P.spec.look) || (st && st.look) || null;
  }
  async function previewLook() {
    const PC = root.PresenterCore;
    if (!PC.presets().length) await PC.loadPresets();
    const look = PC.resolveLook(currentLookId());
    const l = layer(), st = (l && l.status().state) || {};
    const bg = PC.parseBg((P.spec && P.spec.bg) || st.bg || look.bg) || { kind: "none" };
    let meta = null;
    if (bg.kind === "set") {
      if (!(bg.ref in PV.setMeta)) { try { PV.setMeta[bg.ref] = await (await fetch(`/assets/presenter/sets/${bg.ref}/set.json`, { cache: "no-store" })).json(); } catch (_) { PV.setMeta[bg.ref] = null; } }
      meta = PV.setMeta[bg.ref];
    }
    const p = root.KhCutout.paramsFromLook(look, meta), o = P.state.params || {};
    ["chroma", "shadow", "feather", "choke", "temporal", "despill", "segTrust", "wrap", "grain", "lightStrength", "rim", "exposure", "warmth"].forEach((k) => {
      if (o[k] != null && isFinite(o[k])) p[k] = k === "exposure" || k === "warmth" ? (p[k] || 0) + +o[k] : +o[k];
    });
    if (o.autoMatch != null) p.autoMatch = +o.autoMatch;
    if (o.mirror != null) p.mirror = !!o.mirror;
    if (o.room === "auto" || o.room === "wall" || o.room === "dark") p.room = o.room;   // Room, same as the stage
    ["sensitivity", "denoise"].forEach((k) => { if (o[k] != null && isFinite(o[k])) p[k] = +o[k]; });
    if (PV.seg) PV.seg.lowlight = o.lowlight === "off" || o.lowlight === "on" ? o.lowlight : "auto";
    p.drawBg = false; p.breathe = 0;  // the room is the canvas's own CSS background here
    const c = $("cpTestCut");
    c.style.backgroundImage = bg.kind === "set" ? `url(/assets/presenter/sets/${bg.ref}/bg.jpg)` : bg.kind === "image" ? `url(${/^(https?:|\/|data:|blob:)/.test(bg.ref) ? bg.ref : "/project/" + bg.ref.replace(/^\.?\//, "")})` : "";
    c.style.backgroundColor = bg.kind === "color" ? bg.ref : "#1a1d24";
    return { p, name: look.name || look.id || "look", mean: meta && meta.mean };
  }
  async function previewPlate() {
    try {
      const j = await (await fetch("/live/presenter", { cache: "no-store" })).json();
      const url = (j.state && j.state.plate) || (j.meta && j.meta.plate) || "";
      if (url === PV.plate) return;
      PV.plate = url;
      if (!url) { PV.eng.setPlate(null); PV.eng.setNoise && PV.eng.setNoise(null); return; }
      const im = new Image(); im.onload = () => PV.eng && PV.eng.setPlate(im); im.src = url;
      const nu = url.replace(/plate\.png/, "plate-noise.png");   // Calibrate room's noise map, when there is one
      if (nu !== url && PV.eng.setNoise) { const ni = new Image(); ni.onload = () => PV.eng && PV.eng.setNoise(ni); ni.onerror = () => PV.eng && PV.eng.setNoise(null); ni.src = nu; }
    } catch (_) {}
  }
  async function previewMode(m) {
    PV.mode = m;
    P.el.querySelectorAll("[data-tv]").forEach((b) => b.classList.toggle("on", b.dataset.tv === m));
    const c = $("cpTestCut"), info = $("cpTestCutInfo");
    if (m === "raw") { previewStop(); c.hidden = true; info.hidden = true; return true; }
    info.hidden = false; info.textContent = "Starting the cutout preview…";
    try {
      await loadScript("/live_ui/presenter/cutout-gl.js?v=20270102d");
      if (!PV.eng) PV.eng = new root.KhCutout(c, { procW: 640, procH: 360 });
      PV.eng.setOpacity(1); PV.eng.reset();
      PV.eng.setSource($("cpTestVideo"));
      PV.eng.setRect({ x: 0, y: 0, w: 1920, h: 1080 });
      await previewPlate();
      PV.look = await previewLook();
      PV.eng.setParams(PV.look.p); PV.eng.setBackground(null, PV.look.mean || [0.22, 0.22, 0.26]);
    } catch (e) { info.textContent = "The cutout preview cannot run here: " + e.message; PV.mode = "raw"; return false; }
    if (PV.mode !== m) return false;
    PV.eng.setView(m === "matte" ? "matte" : "cutout");
    c.hidden = false;
    if (!PV.segTried) {   // the person model (fills a white shirt): optional — the key alone works without it
      PV.segTried = true;
      loadScript("/live_ui/presenter/segmenter.js?v=20261231p9").then(() => root.KhSegmenter.create({ base: "/vendor/mediapipe", model: "auto" })).then((sg) => { PV.seg = sg; }).catch(() => {});
    }
    previewStart();
    return true;
  }
  function previewStart() {
    cancelAnimationFrame(PV.raf); PV.frames = 0;
    const tick = (now) => {
      if (PV.mode === "raw" || !P.test || !P.el || P.el.hidden) { PV.raf = 0; return; }
      PV.raf = requestAnimationFrame(tick);
      if (PV.last && now - PV.last < 40) return;  // ~25 fps is plenty for a preview
      PV.last = now;
      const v = $("cpTestVideo"); if (!v.videoWidth) return;
      // the matte and the picture are one moment (presenter-layer.js tick): the frame the model saw, with its mask
      let fresh = !PV.seg;
      if (PV.seg) {
        const mk = PV.seg.run(v, now);
        if (mk) { const old = PV.bm; PV.bm = mk.frame || null; PV.eng.setSource(mk.frame || v); PV.eng.setMask(mk.data, mk.w, mk.h, mk); fresh = true; PV.old = old; }
      } else if (PV.eng.src !== v) PV.eng.setSource(v);
      if (fresh && PV.eng.process()) { PV.eng.composite(); PV.frames += 1; }
      if (PV.old) { PV.old.close(); PV.old = null; }
      if (PV.frames % 30 === 1) {
        const st = PV.eng.stats() || {};
        $("cpTestCutInfo").textContent = `${PV.mode === "matte" ? "Matte" : "Cutout"} preview · ${PV.look.name} · person model ${PV.seg ? "on" : "loading / off"} · ${PV.plate ? "wall calibrated" : "wall learned from the picture (Calibrate wall is cleaner still)"}` +
          (st.coverage != null ? ` · you fill ${Math.round(st.coverage * 100)}% of the picture` : "");
      }
    };
    PV.raf = requestAnimationFrame(tick);
  }
  function previewStop() { cancelAnimationFrame(PV.raf); PV.raf = 0; }
  // a look / slider change while the preview runs: follow it
  function previewRefresh() {
    if (PV.mode === "raw" || !PV.eng) return;
    previewLook().then((lk) => { PV.look = lk; PV.eng.setParams(lk.p); }).catch(() => {});
  }
  function open() { build().hidden = false; render(); renderCam(); fillCams(); renderCapture(); clearInterval(P.tick); P.tick = setInterval(() => { render(); renderCapture(); }, 1000); }
  function close() { if (P.test) closeTest(); if (P.el) P.el.hidden = true; clearInterval(P.tick); }
  function toggle() { if (P.el && !P.el.hidden) close(); else open(); }

  async function loadProjectCamera() {
    try { const r = await (await fetch("/live/presenter/camera", { cache: "no-store" })).json(); P.projCam = r && r.camera ? r.camera : null; } catch (_) { P.projCam = null; }
    if (P.cam) Object.assign(P.cam.config, pubCam(camCfg()));
    try { const j = await (await fetch("/live/presenter", { cache: "no-store" })).json(); P.projCapture = (j && j.meta && j.meta.capture) || ""; } catch (_) { P.projCapture = ""; }
  }
  async function boot() {
    await loadProjectCamera();
    const p = prefs().presenter;
    P.state.enabled = !!p.enabled; P.state.params = Object.assign({}, p.params || {}); P.state.view = p.view || "cutout"; P.state.autoFrame = p.autoFrame !== false;
    // Background removal is OFF unless it was switched on (the natural camera is the default); always explicit, so a
    // take's sidecar says which it was (an old sidecar without the key was a cutout take)
    P.state.params.cutout = P.state.params.cutout === true;
    if (syncCamParams()) persist();   // Camera settings → Picture / Mirror the preview only (kept with the camera)
    // Pro camera + Smart camera on unless the user switched them off (never background removal)
    { const before = JSON.stringify(P.state.params); P.state.params = withProDefault(P.state.params); if (JSON.stringify(P.state.params) !== before) persist(); }
    if (P.state.enabled) ensureStream().then(() => post({ enabled: true, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame })).catch(() => {});
    else post({ enabled: false, params: P.state.params, view: P.state.view });
    // a fresh session starts wide (a stage page may remember an earlier move) and the Smart camera follows on/off,
    // the camera switch and Background removal from here on
    post({ smart: { seq: SC.seq, zoom: 1, ease: 0, reason: "boot" } });
    clearInterval(SC.sync); SC.sync = setInterval(() => { smartSync(); proBadge(); }, 500); smartSync(); proBadge();
  }
  root.addEventListener("keydown", onKey, true);
  root.KhPresenterPanel = { open, close, toggle, on: () => P.state.enabled, ensureStream, stream: () => (P.cam && P.cam.live() ? P.cam.stream : null), switchTo,
    camera: () => P.cam, cameraConfig: camCfg, cameraSettings: camSettings, setParams, autoTune, saveCamera: saveCam, useDevice, setMode, releaseStream, loadProjectCamera,
    onStream(fn) { P.streamSubs.push(fn); return () => { P.streamSubs = P.streamSubs.filter((x) => x !== fn); }; }, setEnabled, rawStart, rawStop, rawPause,
    recording: () => !!P.raw, boot, openTest, closeTest, retryCamera, problem: () => problem(layer(), layer() ? layer().status() : null), stageCause, runFix, previewMode, resetAll, scanBackground, forgetScan, punchIn, setSmartCam, setLook, smartLine, setPro, proIsOn, proBadge, _SC: SC, _P: P, _PV: () => PV };
})(window);
