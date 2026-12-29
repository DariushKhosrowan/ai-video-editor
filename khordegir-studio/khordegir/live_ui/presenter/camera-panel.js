/* Presenter Studio — the Studio's "Camera & cutout" panel (Record → Camera & cutout…, or C).

   Puts the owner into the video without a green screen: a live white-wall cutout in the stage preview (what the take
   films), looks / layouts / backgrounds, Calibrate wall, before / after / matte views, edge + colour sliders.
   Every change goes to POST /live/presenter/set, so every stage page (the preview, the desktop app's recording stage)
   follows at once; the settings are kept in the Studio prefs (prefs.presenter).

   Hotkeys (also while recording): Alt+1 off · Alt+2 corner · Alt+3 side · Alt+4 full · Alt+5 next look · Alt+0 cutout on/off.
   While recording, the raw camera is recorded beside the take (<take>.camera.webm) with the switch timeline
   (<take>.presenter.json), so Export can redo the cutout at full quality (khordegir presenter composite).

   window.KhPresenterPanel: open() · close() · toggle() · on() · ensureStream() · switchTo(spec) · rawStart(take, clock) · rawStop()
*/
(function (root) {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const LOOKS = [["dark-studio", "Dark studio"], ["dark-studio-warm", "Dark studio – warm lamp"], ["dark-studio-cool", "Dark studio – cool"], ["neutral", "Neutral"], ["black", "Black"], ["calm-study", "Calm study"], ["library-window", "Library by window"], ["modern-studio", "Modern studio"], ["slide", "In front of the slide"], ["corner-bubble", "Corner bubble"]];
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
    spec: {}, raw: null, sendTimer: 0, status: null,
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

  // ---------------------------------------------------------------- camera
  async function ensureStream() {
    if (P.stream && P.stream.getVideoTracks().some((t) => t.readyState === "live")) return P.stream;
    if (P.opening) return P.opening;
    const p = prefs(), hd = p.presenter.quality === "1080p";
    P.opening = navigator.mediaDevices.getUserMedia({ audio: false, video: {
      deviceId: p.camDev ? { exact: p.camDev } : undefined, width: { ideal: hd ? 1920 : 1280 }, height: { ideal: hd ? 1080 : 720 }, frameRate: { ideal: 30 } } })
      .then((s) => { P.stream = s; P.opening = null; return s; })
      .catch((e) => { P.opening = null; say("Camera: " + e.message, true); throw e; });
    return P.opening;
  }
  function releaseStream() {
    if (P.raw) return; // never while the raw camera is recording
    if (P.stream) P.stream.getTracks().forEach((t) => t.stop());
    P.stream = null;
  }
  async function lockExposure(on) {
    const s = await ensureStream().catch(() => null), t = s && s.getVideoTracks()[0];
    if (!t || !t.getCapabilities) return "this camera does not report its controls";
    const caps = t.getCapabilities(), adv = {};
    if (caps.exposureMode && caps.exposureMode.includes(on ? "manual" : "continuous")) adv.exposureMode = on ? "manual" : "continuous";
    if (caps.whiteBalanceMode && caps.whiteBalanceMode.includes(on ? "manual" : "continuous")) adv.whiteBalanceMode = on ? "manual" : "continuous";
    if (caps.focusMode && caps.focusMode.includes(on ? "manual" : "continuous")) adv.focusMode = on ? "manual" : "continuous";
    if (!Object.keys(adv).length) return "this camera / browser cannot lock exposure — set it in the camera's own app";
    try { await t.applyConstraints({ advanced: [adv] }); return on ? "exposure, white balance and focus locked" : "camera back on automatic"; }
    catch (e) { return "could not lock: " + e.message; }
  }

  // ---------------------------------------------------------------- switching (also the hotkeys)
  function switchTo(spec, why) {
    P.spec = Object.assign({}, spec);
    if (P.raw) P.raw.log.push(Object.assign({ t: +P.raw.clock().toFixed(3) }, spec));
    post({ spec: P.spec, enabled: P.state.enabled });
    render();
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
    const k = ev.code && ev.code.startsWith("Digit") ? ev.code.slice(5) : ev.key;
    const map = { 1: "off", 2: "corner", 3: "side", 4: "full" };
    if (map[k]) {
      ev.preventDefault();
      if (!P.state.enabled && map[k] !== "off") setEnabled(true);
      switchTo(Object.assign({}, P.spec, { layout: map[k] }), "Presenter: " + map[k]);
    } else if (k === "5") { ev.preventDefault(); if (!P.state.enabled) setEnabled(true); nextLook(); }
    else if (k === "0") { ev.preventDefault(); setEnabled(!P.state.enabled); say(P.state.enabled ? "Cutout on" : "Cutout off"); }
  }

  // ---------------------------------------------------------------- raw camera beside the take
  function pickMime() {
    const c = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/mp4;codecs=avc1", "video/webm"];
    return c.find((m) => root.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)) || "";
  }
  async function rawStart(take, clock) {
    if (!P.state.enabled || !take || !take.id || !root.MediaRecorder) return null;
    const s = await ensureStream().catch(() => null); if (!s) return null;
    const mime = pickMime(), ext = /mp4/.test(mime) ? "mp4" : "webm";
    let side = null;
    try {
      side = await (await fetch("/live/rec/camera/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ take: take.id, ext }) })).json();
    } catch (_) { side = null; }
    if (!side || !side.ok) { say("Raw camera not recorded: " + ((side && side.error) || "server unreachable"), "warn"); return null; }
    const st = s.getVideoTracks()[0].getSettings();
    // high bitrate: this file is the source of the export's high-quality cutout
    const bps = Math.round(Math.min(40e6, Math.max(12e6, (st.width || 1280) * (st.height || 720) * (st.frameRate || 30) * 0.4)));
    const mr = new MediaRecorder(s, Object.assign({ videoBitsPerSecond: bps }, mime ? { mimeType: mime } : {}));
    const raw = { id: side.id, file: side.file, mr, sent: 0, chain: Promise.resolve(), clock, t0: clock(), log: [], failed: false,
      settings: { width: st.width, height: st.height, fps: st.frameRate, mime: mr.mimeType || mime, bitrate: bps } };
    raw.log.push(Object.assign({ t: +raw.t0.toFixed(3), enabled: true }, P.spec));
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
    await raw.chain;
    const lay = layer(), st = lay ? lay.status() : {};
    const doc = Object.assign({
      version: 1, camera: raw.file.split(/[\\/]/).pop(), offset: +(raw.startedAt != null ? raw.startedAt : raw.t0).toFixed(3),
      note: "offset = seconds on the take's clock when the camera file starts; events t on the take clock",
      settings: raw.settings, look: st.state || null, params: P.state.params, enabled: P.state.enabled, autoFrame: P.state.autoFrame,
      plate: (st.plate && prefs().presenter.plateFile) || "presenter/plate.png", events: raw.log, failed: raw.failed,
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
  function css() {
    if ($("camPanelCss")) return;
    const st = document.createElement("style"); st.id = "camPanelCss";
    st.textContent = `
    #camPanel { position: fixed; right: 16px; top: 56px; width: 340px; max-height: calc(100vh - 80px); overflow: auto; z-index: 900;
      background: var(--k-panel, #16181d); color: var(--k-text, #eee); border: 1px solid var(--k-line-strong, #333); border-radius: 12px;
      box-shadow: 0 18px 50px rgba(0,0,0,.45); font: 13px/1.35 Inter, system-ui, sans-serif; }
    #camPanel header { display: flex; align-items: center; gap: 8px; padding: 10px 12px; cursor: move; border-bottom: 1px solid var(--k-line-strong, #333); font-weight: 600; }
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
    #camPanel kbd { font-size: 10px; opacity: .65; margin-left: 3px; }`;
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
      const thumb = ["dark-studio", "dark-studio-warm", "dark-studio-cool", "neutral", "black", "calm-study", "library-window", "modern-studio"].includes(id) ? `<img alt="" src="/assets/presenter/sets/${id}/thumb.jpg">`
        : `<span class="sw" style="background:${id === "slide" ? "linear-gradient(135deg,#334,#556 60%,#223)" : "linear-gradient(135deg,#2b3240,#1a1d24)"}"></span>`;
      return `<button type="button" class="chip look" data-look="${id}" data-i="${i}">${thumb}<b>${esc(name)}</b></button>`;
    }).join("");
    el.innerHTML = `
      <header data-drag>🎥 Camera &amp; cutout <button type="button" class="x" data-close aria-label="Close">×</button></header>
      <section><label class="toggle"><input type="checkbox" id="cpOn"> Show me — live cutout (no green screen)<kbd>Alt+0</kbd></label>
        <div class="stat" id="cpStat">Off — nothing runs while it is off.</div></section>
      <section><h4>Look</h4><div class="row" id="cpLooks">${looks}</div><kbd>Alt+5 next look</kbd></section>
      <section><h4>Layout</h4><div class="row" id="cpLayouts">${LAYOUTS.map(([v, n, k]) => `<button type="button" class="chip" data-layout="${v}">${n}<kbd>${k}</kbd></button>`).join("")}</div>
        <div class="row" id="cpPos" style="margin-top:6px"></div>
        <label class="sl" id="cpSizeRow"><span>Bubble size</span><input type="range" id="cpSize" min="0.14" max="0.40" step="0.01"><output id="cpSizeV"></output></label></section>
      <section><h4>Background</h4><select id="cpBg" style="width:100%">
          <option value="">The look's own</option><option value="dark-studio">Dark studio — a real dim room (default)</option><option value="set:dark-studio-warm">Dark studio — warm lamp</option><option value="set:dark-studio-cool">Dark studio — cool</option><option value="neutral">Neutral — warm-grey paper backdrop</option><option value="black">Black — clean deep black</option><option value="stage">The slide (sharp)</option><option value="stage-blur">The slide, depth-blurred</option>
          <option value="set:calm-study">Set: Calm study</option><option value="set:library-window">Set: Library by window</option><option value="set:modern-studio">Set: Modern studio</option>
          <option value="#101418">Plain dark</option><option value="#f2efe8">Plain light</option><option value="custom">Image / video from the project…</option></select>
        <input type="text" id="cpBgFile" placeholder="img/room.jpg or loops/fire.mp4 (in the project folder)" hidden style="width:100%;margin-top:6px"></section>
      <section><h4>View</h4><div class="row" id="cpViews"><button type="button" class="chip" data-view="cutout">Cutout</button><button type="button" class="chip" data-view="before">Before</button><button type="button" class="chip" data-view="matte">Matte</button>
        <button type="button" class="chip" id="cpGuides">Guides</button><button type="button" class="chip" id="cpAuto">Auto-frame</button></div></section>
      <section><h4>Wall</h4><div class="row"><button type="button" class="chip" id="cpCal">Calibrate wall</button><button type="button" class="chip" id="cpLock">Lock exposure</button></div>
        <div class="stat" id="cpCalStat">Step out of the picture, click Calibrate wall: 2 s of the empty wall makes the cut much cleaner.</div></section>
      <section><details id="cpAdv"><summary>Edges, light &amp; colour</summary>
        ${SLIDERS.map(([k, n, a, b, st, tip]) => `<label class="sl" title="${esc(tip)}"><span>${esc(n)}</span><input type="range" data-p="${k}" min="${a}" max="${b}" step="${st}"><output data-o="${k}"></output></label>`).join("")}
        <label class="toggle" style="font-weight:400"><input type="checkbox" id="cpMirror"> Mirror the camera</label>
        <label class="toggle" style="font-weight:400"><input type="checkbox" id="cpHd"> Camera 1080p (sharper, more CPU)</label>
        <div class="row" style="margin-top:6px"><button type="button" class="chip" id="cpReset">Reset to the look</button></div></details></section>`;
    document.body.appendChild(el);
    P.el = el;
    el.querySelector("[data-close]").onclick = close;
    $("cpOn").onchange = () => setEnabled($("cpOn").checked);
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
      persist(); sendSoon({ params: P.state.params });
    }));
    $("cpMirror").onchange = () => { P.state.params.mirror = $("cpMirror").checked; persist(); post({ params: P.state.params }); };
    $("cpHd").onchange = () => { prefs().presenter.quality = $("cpHd").checked ? "1080p" : "720p"; persist(); if (!P.raw) { releaseStream(); if (P.state.enabled) ensureStream().then(() => post({ enabled: true, reset: false })); } };
    $("cpReset").onclick = () => { P.state.params = {}; persist(); post({ params: {} }); render(); };
    $("cpCal").onclick = calibrate;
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
  async function calibrate() {
    const l = layer(); if (!l) { say("The stage is not loaded yet", true); return; }
    if (!P.state.enabled) setEnabled(true);
    const st = $("cpCalStat");
    for (let n = 3; n >= 1; n--) { st.textContent = `Step out of the picture… ${n}`; await new Promise((r) => setTimeout(r, 1000)); }
    st.textContent = "Reading the empty wall…";
    try {
      const url = await l.calibrate(24);
      const blob = await (await fetch(url)).blob();
      const r = await (await fetch("/live/presenter/plate", { method: "POST", body: blob })).json();
      st.textContent = r.ok ? "✓ Wall calibrated — saved with this project. Step back in." : "Calibrated for now (not saved: " + r.error + ")";
    } catch (e) { st.textContent = "Could not calibrate: " + e.message; }
  }
  function render() {
    if (!P.el) return;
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
    $("cpMirror").checked = !!P.state.params.mirror; $("cpHd").checked = prefs().presenter.quality === "1080p";
    const stat = $("cpStat");
    if (!P.state.enabled) stat.textContent = "Off — nothing runs while it is off.";
    else if (ls) stat.textContent = (ls.error ? "⚠ " + ls.error + " · " : "") + `${lay} · ${ls.fps || 0} fps · ${ls.ms} ms a frame · person model ${ls.model}${ls.segMs ? " " + ls.segMs + " ms" : ""}${ls.plate ? " · wall calibrated" : " · wall not calibrated"}${ls.low ? " · low power" : ""}${P.raw ? " · ● recording raw camera" : ""}`;
  }
  function open() { build().hidden = false; render(); clearInterval(P.tick); P.tick = setInterval(render, 1000); }
  function close() { if (P.el) P.el.hidden = true; clearInterval(P.tick); }
  function toggle() { if (P.el && !P.el.hidden) close(); else open(); }

  function boot() {
    const p = prefs().presenter;
    P.state.enabled = !!p.enabled; P.state.params = Object.assign({}, p.params || {}); P.state.view = p.view || "cutout"; P.state.autoFrame = p.autoFrame !== false;
    if (P.state.enabled) ensureStream().then(() => post({ enabled: true, params: P.state.params, view: P.state.view, autoFrame: P.state.autoFrame })).catch(() => {});
    else post({ enabled: false, params: P.state.params, view: P.state.view });
  }
  root.addEventListener("keydown", onKey, true);
  root.KhPresenterPanel = { open, close, toggle, on: () => P.state.enabled, ensureStream, stream: () => P.stream, switchTo, setEnabled, rawStart, rawStop, rawPause,
    recording: () => !!P.raw, boot, _P: P };
})(window);
