/* Presenter Studio — the presenter inside the stage page (live_ui/stage.html).

   The cutout lives IN the stage, so whatever films the stage (the Studio's tab capture cropped to #stageBox, the
   desktop app's off-screen 1920×1080 stage) films him too, exactly as previewed. Layers:

     #plBack  (under #stage)  set / colour behind the stage card in the "side" layout
     #stage                   the slides (moved into a card for "side")
     #plFront (over #stage)   set background + mid layer · stage blur · the person (WebGL canvas) · set foreground

   State = PresenterCore state {look, layout, bg, pos, size}. It changes on a beat (video.yaml keys in the slide
   payload) or a live switch (Camera panel / Alt+1…5 → POST /live/presenter/set → the live feed → onLive).
   Transitions: 0.6 s, or 1.6 s gentle for edit_style: calm (crossfades + glides only, never a pop).
   Cost: nothing at all runs while the layout is "off" or the cutout is disabled. */
(function (root) {
  "use strict";
  const PC = () => root.PresenterCore;
  const q = new URLSearchParams(location.search);
  const capture = q.get("capture") === "1";
  const L = {
    enabled: false, state: null, look: null, meta: {}, calm: false, beatSpecSeq: 0, liveSeq: -1, override: null,
    engine: null, seg: null, segTried: false, stream: null, video: null, running: false, raf: 0, last: 0, frame: 0,
    rect: null, from: null, to: null, tStart: 0, tDur: 0, reframer: null, params: {}, view: "cutout", plate: "",
    low: false, autoFrame: true, fpsCap: 30, stats: { fps: 0, ms: 0, segMs: 0 }, setCache: {}, setMeta: null, flicker: 0,
    // the natural camera (Background removal off — the default): its own canvas and loop, no model, no matte
    nat: null, natRunning: false, natRaf: 0, natLast: 0, natRect: null, natWin: null, natFrom: null, natFadeTo: 0, natReframer: null,
    // Smart look's meter + stabilizer, and the Smart camera's current move (posted by the Camera panel)
    meter: null, stab: null, stabCor: [0, 0], smart: { seq: -1, from: 1, to: 1, t0: 0, ease: 0 },
  };
  // Background removal (Camera panel switch, params.cutout): off unless switched on → the real camera picture, cropped
  const natural = () => !(L.params && L.params.cutout === true);
  let els = null;

  function css() {
    if (document.getElementById("plStyle")) return;
    const st = document.createElement("style"); st.id = "plStyle";
    st.textContent = `
      #stage { position: relative; z-index: 1; transform-origin: 0 0; }
      .pl-layer { position: fixed; left: 0; top: 0; width: 1920px; height: 1080px; pointer-events: none; overflow: hidden; }
      #plBack { z-index: 0; } #plFront { z-index: 50; }
      .pl-fill { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; }
      .pl-blur { position: absolute; inset: 0; opacity: 0; backdrop-filter: blur(18px) saturate(1.05) brightness(0.82); -webkit-backdrop-filter: blur(18px) brightness(0.82); }
      #plPerson, #plNatural { position: absolute; inset: 0; width: 1920px; height: 1080px; opacity: 0; }
      .pl-card { box-shadow: 0 30px 80px rgba(0,0,0,.45); border-radius: 18px; overflow: hidden; }
      .pl-guides { position: absolute; inset: 0; opacity: 0; transition: opacity .3s; }
      .pl-guides.on { opacity: 1; }
      .pl-guides i { position: absolute; background: rgba(255,255,255,.35); }
      .pl-err { position: absolute; right: 64px; bottom: 64px; width: 620px; padding: 26px 30px; border-radius: 18px; display: none;
        background: rgba(20,22,28,.92); color: #fff; font: 500 26px/1.35 system-ui, sans-serif; box-shadow: 0 20px 60px rgba(0,0,0,.5);
        border: 2px solid rgba(255,120,90,.85); }
      .pl-err.on { display: block; }
      .pl-err b { display: block; font-size: 32px; margin-bottom: 8px; color: #ffb4a0; }
      .pl-err small { display: block; margin-top: 10px; font-size: 21px; opacity: .75; }
    `;
    document.head.appendChild(st);
  }
  function mk(tag, cls, parent, id) { const e = document.createElement(tag); if (cls) e.className = cls; if (id) e.id = id; parent.appendChild(e); return e; }
  function build() {
    if (els) return els;
    css();
    const back = mk("div", "pl-layer", document.body, "plBack");
    const front = mk("div", "pl-layer", document.body, "plFront");
    els = {
      back, front,
      backBg: mk("img", "pl-fill", back), backColor: mk("div", "pl-fill", back),
      bg: mk("img", "pl-fill", front), bgVideo: mk("video", "pl-fill", front), color: mk("div", "pl-fill", front),
      mid: mk("img", "pl-fill", front), blur: mk("div", "pl-blur", front),
      person: mk("canvas", "", front, "plPerson"), nat: mk("canvas", "", front, "plNatural"), fg: mk("img", "pl-fill", front), guides: mk("div", "pl-guides", front),
      err: mk("div", "pl-err", front, "plErr"),
    };
    els.bgVideo.muted = true; els.bgVideo.loop = true; els.bgVideo.playsInline = true;
    // framing guides: rule of thirds, headroom line, eye line (Camera panel → Guides; never while capture=1 records)
    const g = els.guides;
    [[1 / 3, 0, 1, 0], [2 / 3, 0, 1, 0], [0, 1 / 3, 0, 1], [0, 2 / 3, 0, 1]].forEach(([x, y, v, h]) => {
      const i = mk("i", "", g); Object.assign(i.style, v ? { left: x * 100 + "%", top: 0, width: "2px", height: "100%" } : { top: y * 100 + "%", left: 0, height: "2px", width: "100%" });
    });
    const hr = mk("i", "", g); Object.assign(hr.style, { top: "9%", left: 0, width: "100%", height: "2px", background: "rgba(255,200,80,.6)" });
    const sz = Math.min(1, window.innerWidth / 1920);
    void sz;
    return els;
  }
  function fade(el, on, dur) { el.style.transition = `opacity ${dur}s ease-in-out`; el.style.opacity = on ? "1" : "0"; }
  const durNow = () => PC().transitionSeconds(L.calm);
  // a camera / graphics failure is shown ON the stage preview (never a silent, empty stage). Not on the desktop app's
  // recording stage (capture=1): that picture is the take, and the Studio's Camera panel shows the same error.
  function showError(info) {
    L.camError = info ? { code: info.code, title: info.title, message: info.message, detail: info.detail || "" } : null;
    L.error = info ? info.title + ": " + info.message : "";
    if (!els) return;
    const on = !!info && !capture && L.enabled && L.state && L.state.layout !== "off";
    els.err.classList.toggle("on", on);
    if (on) els.err.innerHTML = "";
    if (on) {
      const b = document.createElement("b"); b.textContent = "📷 " + info.title;
      const t = document.createElement("div"); t.textContent = info.message;
      const sm = document.createElement("small"); sm.textContent = "Studio → Record → Camera & cutout → Test camera (Alt+9)";
      els.err.append(b, t, sm);
    }
  }
  function clearError() { if (L.camError || L.error) showError(null); }
  let retryTimer = 0;
  function retrySoon() {   // a camera that was busy / unplugged / not yet allowed: try again while the presenter is wanted
    clearTimeout(retryTimer);
    retryTimer = setTimeout(() => { if (L.enabled && L.state && L.state.layout !== "off" && !L.running) applyState(false); }, 3000);
  }
  const assetUrl = (ref) => (/^(https?:|\/|data:|blob:)/.test(ref) ? ref : "/project/" + ref.replace(/^\.?\//, ""));

  async function loadSet(id) {
    if (L.setCache[id]) return L.setCache[id];
    const base = `/assets/presenter/sets/${id}/`;
    const meta = await (await fetch(base + "set.json", { cache: "no-store" })).json();
    const img = new Image(); img.src = base + "bg.jpg"; await img.decode().catch(() => {});
    return (L.setCache[id] = { id, base, meta, img });
  }

  // ---------------------------------------------------------------- engine + camera
  async function ensureEngine() {
    build();
    if (!L.engine) {
      const c = els.person;
      c.width = capture ? 1920 : 1280; c.height = capture ? 1080 : 720;
      try { L.engine = new root.KhCutout(c, { procW: L.low ? 480 : 640, procH: L.low ? 270 : 360 }); L.engine.setOpacity(0); }
      catch (e) { showError(PC().cameraErrorInfo({ name: "WebGL", message: "WebGL2 unavailable: " + e.message })); return false; }
      if (L.plate) setPlateUrl(L.plate);
    }
    ensureSeg();
    return true;
  }
  function ensureNat() {
    build();
    if (!L.nat) {
      const c = els.nat;
      c.width = capture ? 1920 : 1280; c.height = capture ? 1080 : 720;
      // Smart look (exposure / white balance from the face, even light, skin, denoise, grade, vignette, shadow) when loaded
      try { L.nat = new (root.KhSmartLookCam || root.KhNaturalCam)(c); L.nat.setOpacity(0); }
      catch (e) { showError(PC().cameraErrorInfo({ name: "Error", message: "camera canvas unavailable: " + e.message })); return false; }
    }
    return true;
  }
  // the person model: Camera panel → Advanced → Person model (default / Balanced = the square 256×256 selfie model —
  // 1.8× the landscape model's rows on a 16:9 frame, so a raised hand's fingers and the gap to the head stay apart;
  // Fast = the landscape 256×144 one (least CPU, Low power always uses it), Best =
  // the square one, Best = multiclass on the GPU delegate; Low power always Fast). A change reloads it.
  // P10: "auto" (the default) = Balanced (square); Low power always Fast. Best (multiclass + the hand detail pass) is a
  // choice; P9's "Best on a real GPU" auto missed the grey-room gate. Best measured too slow (> 30 ms a frame after
  // 2 s) still steps down to Balanced when it was picked by auto.
  function segWanted() {
    const m = (L.params && L.params.segModel) || (L.look && L.look.matte && L.look.matte.model) || "auto";
    if (L.low && m !== "landscape") return "landscape";
    return m === "auto" && L.segDown ? "square" : m;
  }
  function ensureSeg() {
    if (!root.KhSegmenter || L.params.model === false) return;
    const want = segWanted();
    if (L.segTried && L.segModel === want) return;
    L.segTried = true; L.segModel = want;
    const old = L.seg; L.seg = null; if (old) { try { old.close(); } catch (_) {} }
    L.segFailed = false;
    const failed = () => { if (L.segModel !== want) return; L.segFailed = true; if (L.engine && L.state) L.engine.setParams(lookParams()); };
    root.KhSegmenter.create({ base: "/vendor/mediapipe", model: want }).then((s) => {
      if (L.segModel !== want) { if (s) s.close(); return; }
      L.seg = s; if (!s) { failed(); return; }
      L.segN = 0; L.lag = { n: 0, e2e: 0, model: 0 };
      // a result lands → composite it NOW (not at the next animation tick): the picture is the model's run behind
      // the camera and nothing more (P9 — the P8 sync waited up to a whole tick on top)
      if (s.worker) s.onresult = (m) => { L.pending = m; if (L.running && !L.inTick) drawFresh(performance.now()); };
    }, failed);
  }
  // ONE camera (docs/CAMERA-SETTINGS-PLAN.md A1, A4): the Studio's embedded stage borrows the Camera panel's shared
  // stream and follows it when the camera, its mode or a re-open after an unplug replaces it; a stand-alone stage page
  // (the desktop app's off-screen recording stage, a /stage tab) opens exactly the camera + mode the Studio chose — the
  // live presenter state's `camera` — through its own KhCamera (id, then name; recovers by itself), never the system
  // default at a fixed 1280×720.
  function panel() { try { return root.parent && root.parent !== root && root.parent.KhPresenterPanel ? root.parent.KhPresenterPanel : null; } catch (_) { return null; } }
  function useStream(s) {
    if (!s || !s.getVideoTracks || !s.getVideoTracks().length) return false;
    const changed = L.stream !== s;
    L.stream = s;
    s.getVideoTracks().forEach((t) => {
      t.onended = () => {
        if (L.stream !== s) return;
        L.stream = null;
        showError(PC().cameraErrorInfo({ name: "NotReadableError", message: "the camera stopped (unplugged or taken by another app)" }));
        L.running && stop(true); retrySoon();
      };
    });
    if (!L.video) { L.video = document.createElement("video"); L.video.muted = true; L.video.playsInline = true; }
    if (L.video.srcObject !== s) { L.video.srcObject = s; L.video.play().catch(() => {}); }
    if (L.engine) L.engine.setSource(L.video);
    if (L.nat) L.nat.setSource(L.video);
    clearError();
    if (changed) { try { checkPlateCam(); } catch (_) {} }
    // a replacement stream (new camera / mode / recovered after an unplug) while the presenter is wanted: run again now
    if (changed && L.enabled && L.state && L.state.layout !== "off" && !L.running && !L.natRunning && !L.starting) {
      clearTimeout(retryTimer); retryTimer = setTimeout(() => { if (L.enabled && L.state && L.state.layout !== "off" && !L.running && !L.natRunning) applyState(false); }, 50);
    }
    return true;
  }
  function camInfoError(e) { return PC().cameraErrorInfo(e || { name: "NotFoundError", message: "no camera" }); }
  async function ensureCamera() {
    if (L.stream && L.stream.getVideoTracks().some((t) => t.readyState === "live")) return L.stream;
    L.starting = true;
    try { return await ensureCameraNow(); } finally { L.starting = false; }
  }
  async function ensureCameraNow() {
    let s = null, err = null;
    const pn = panel();
    if (pn) {
      if (!L.unsub && pn.onStream) L.unsub = pn.onStream((st, info, e) => { if (st && st.getVideoTracks().some((t) => t.readyState === "live")) useStream(st); else if (e) showError(camInfoError({ name: "", message: e.raw || e.title || String(e) })); });
      try { s = await pn.ensureStream(); } catch (e) { s = null; err = e; }
    }
    if (!s && root.khPresenterTestStream) s = root.khPresenterTestStream;
    if (!s && !pn && !(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)) err = err || { name: "NotSupportedError", message: "navigator.mediaDevices is not available (insecure page?)" };
    else if (!s && !pn && root.KhCamera) {
      if (!L.cam) {
        L.cam = root.KhCamera.create({ config: L.camCfg || (L.prefs && L.prefs.camDev ? { deviceId: L.prefs.camDev } : {}) });
        L.cam.subscribe((st) => { if (st && st.getVideoTracks().some((t) => t.readyState === "live")) useStream(st); });
      }
      try { s = await L.cam.open(L.camCfg || undefined); L.ownStream = true; } catch (e) { err = e; }
    }
    if (!s) { showError(camInfoError(err)); return null; }
    if (!useStream(s)) { showError(camInfoError({ name: "NotFoundError", message: "the stream has no video track" })); return null; }
    if (L.video.readyState < 2) await L.video.play().catch(() => {});
    return s;
  }
  // which camera is on now (label + size): a background scan made with another camera, or at another size, no longer
  // matches the room as this camera sees it — it is ignored at once ("Background scan out of date — re-scan")
  function camNow() {
    const v = L.video, t = L.stream && L.stream.getVideoTracks()[0];
    return { label: (t && t.label) || "", w: (v && v.videoWidth) || 0, h: (v && v.videoHeight) || 0 };
  }
  function checkPlateCam() {
    if (!L.engine || !L.engine.setPlateStale) return;
    const pm = L.plateMeta && L.plateMeta.cam, c = camNow();
    let why = "";
    if (L.plate && pm && c.w) {
      if (pm.label && c.label && pm.label !== c.label) why = `it was made with another camera (${pm.label})`;
      else if (pm.w && pm.h && (pm.w !== c.w || pm.h !== c.h)) why = `it was made at ${pm.w}×${pm.h}, the camera is now ${c.w}×${c.h}`;
    }
    if (why !== (L.plateWhy || "")) { L.plateWhy = why; L.engine.setPlateStale(why); }
  }
  function setPlateUrl(url) {
    L.plate = url || "";
    L.plateMeta = null; L.plateWhy = ""; if (L.engine && L.engine.setPlateStale) L.engine.setPlateStale("");
    if (!L.engine) return;
    if (!url) { L.engine.setPlate(null); L.engine.setNoise(null); return; }
    // the scan's camera (plate.json beside it; an older scan has none → judged by the picture alone, _plateStats)
    const mu = url.replace(/plate\.png/, "plate.json");
    if (mu !== url) fetch(mu, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).then((j) => { if (L.plate === url) { L.plateMeta = j; checkPlateCam(); } }).catch(() => {});
    const im = new Image(); im.onload = () => L.engine && L.engine.setPlate(im); im.src = url;
    // Calibrate room's noise map lives beside the plate (plate.png → plate-noise.png); an old calibration has none
    const nu = url.replace(/plate\.png/, "plate-noise.png");
    if (nu !== url) { const ni = new Image(); ni.onload = () => L.engine && L.engine.setNoise(ni); ni.onerror = () => L.engine && L.engine.setNoise(null); ni.src = nu; }
  }

  // ---------------------------------------------------------------- state → picture
  // Camera settings → Picture: software camera settings as the shaders' vector (camera_sw.py mirrors it on Export)
  const SW_KEYS = ["ev", "warmth", "tint", "brightness", "contrast", "saturation", "sharpness"];
  function swVec(sw) {
    if (!sw || typeof sw !== "object") return null;
    const v = SW_KEYS.map((k) => (isFinite(+sw[k]) ? +sw[k] : 0));
    return v.some((x) => Math.abs(x) > 1e-6) ? v : null;
  }
  // the picture shown mirrored: the recording's own mirror, or "Mirror the preview only" — never on the desktop app's
  // recording stage (capture=1: that picture IS the take)
  function mirrorNow() { const o = L.params || {}; return !!o.mirror || (!!o.mirrorPreview && !capture); }
  function natParams() { return { mirror: mirrorNow(), sw: swVec((L.params || {}).camSw) }; }
  function lookParams() {
    const look = PC().resolveLook(L.state.look);
    L.look = look;
    const p = root.KhCutout.paramsFromLook(look, L.setMeta);
    const o = L.params || {};
    // the Camera panel's sliders are offsets on the look (0 = the look's own value)
    ["chroma", "shadow", "feather", "choke", "temporal", "despill", "segTrust", "wrap", "grain", "lightStrength", "rim", "exposure", "warmth"].forEach((k) => {
      if (o[k] != null && isFinite(o[k])) p[k] = k in { exposure: 1, warmth: 1 } ? (p[k] || 0) + +o[k] : +o[k];
    });
    if (o.autoMatch != null) p.autoMatch = +o.autoMatch;
    // person-model matte + real-room backgrounds + Presenter polish (Camera panel; null = the look's own)
    if (o.matte === "ml" || o.matte === "key") p.matte = o.matte;
    ["bgBlur", "bgDim", "bgDesat", "polish", "plateFuse", "mlTemporal", "edgeSoft"].forEach((k) => { if (o[k] != null && isFinite(o[k])) p[k] = +o[k]; });
    if (o.edgeSoft != null && isFinite(o.edgeSoft)) { const e = Math.max(0, Math.min(1, +o.edgeSoft)); p.gfEps = 0.0002 + e * 0.002; p.edgeLo = 0.06 * (1 - e); p.edgeHi = 1 - 0.06 * (1 - e); }   // 0.5 = the look's own
    if (o.polishOn != null) p.polishOn = !!o.polishOn;
    const rbg = PC().parseBg(L.state && L.state.bg) || {};
    p.bgMode = rbg.kind === "room" && L.state.layout !== "corner" ? rbg.ref : "none";
    if (p.bgMode !== "none") p.matte = "ml";   // his own room behind him needs the person model
    // the person model could not load (no WebAssembly / blocked): a cut-out look falls back to the room key, which
    // needs no model; the room looks show the plain camera (the engine's no-person fallback) — never an empty frame
    else if ((L.segFailed || !root.KhSegmenter || o.model === false) && o.matte !== "ml") p.matte = "key";
    if (!p.plateFuse && p.plateFuse !== 0) p.plateFuse = 1;
    // Room (Camera panel → Room): auto | wall | dark, and the dark-room key's sensitivity / denoise
    if (o.room === "auto" || o.room === "wall" || o.room === "dark") p.room = o.room;
    ["sensitivity", "denoise"].forEach((k) => { if (o[k] != null && isFinite(o[k])) p[k] = +o[k]; });
    if (L.seg) L.seg.lowlight = o.lowlight === "off" || o.lowlight === "on" ? o.lowlight : "auto";
    if (o.mirror != null || o.mirrorPreview) p.mirror = mirrorNow();
    p.camSw = swVec(o.camSw);
    // Capture (Camera panel → Camera → Capture, or video.yaml presenter_capture): white-wall | dark-room | auto
    p.capture = PC().captureMode(o.capture || (L.meta && L.meta.capture) || "", "");
    if (L.seg === null && o.model === false) p.segTrust = 0;
    // integrated looks draw the room in the engine (occlusion, vignette, one grain) — only full screen over a set;
    // the room breathes only in calm episodes
    const bgk = PC().parseBg(L.state && L.state.bg) || {};
    p.drawBg = !!(p.drawBg && L.state && L.state.layout === "full" && bgk.kind === "set");
    if (!L.calm) p.breathe = 0;
    return p;
  }
  async function applyState(animate) {
    if (!L.state) return;
    build();
    const st = L.state, on = L.enabled && st.layout !== "off";
    const dur = animate === false ? 0 : durNow();
    const bg = PC().parseBg(st.bg) || { kind: "none" };
    L.setMeta = null;
    let setInfo = null;
    if (on && bg.kind === "set") { try { setInfo = await loadSet(bg.ref); L.setMeta = setInfo.meta; } catch (_) { setInfo = null; } }
    if (L.state !== st) return; // a newer switch arrived while the set loaded
    const front = on && st.layout === "full", side = on && st.layout === "side";
    // full: the set covers the stage; side: the set is behind the stage card; stage / stage-blur: the slide stays
    const coverBg = front && (bg.kind === "set" || bg.kind === "image" || bg.kind === "video" || bg.kind === "color");
    if (setInfo) {
      const want = setInfo.base + "bg.jpg";
      [els.bg, els.backBg].forEach((e) => { if (e.getAttribute("src") !== want) e.src = want; });
      const lay = (setInfo.meta && setInfo.meta.layers) || { mid: 1, fg: 1 };  // a photographic plate has no depth layers
      if (lay.mid && els.mid.getAttribute("src") !== setInfo.base + "mid.png") els.mid.src = setInfo.base + "mid.png";
      if (lay.fg && els.fg.getAttribute("src") !== setInfo.base + "fg.png") els.fg.src = setInfo.base + "fg.png";
      if (!lay.mid) els.mid.removeAttribute("src");
      if (!lay.fg) els.fg.removeAttribute("src");
    } else if (bg.kind === "image") {
      const u = assetUrl(bg.ref); [els.bg, els.backBg].forEach((e) => { if (e.getAttribute("src") !== u) e.src = u; });
    }
    if (bg.kind === "video") { const u = assetUrl(bg.ref); if (els.bgVideo.getAttribute("src") !== u) { els.bgVideo.src = u; } if (front) els.bgVideo.play().catch(() => {}); }
    else if (!els.bgVideo.paused) els.bgVideo.pause();
    if (bg.kind === "color") { els.color.style.background = bg.ref; els.backColor.style.background = bg.ref; }
    fade(els.bg, coverBg && (bg.kind === "set" || bg.kind === "image"), dur);
    fade(els.bgVideo, coverBg && bg.kind === "video", dur);
    fade(els.color, coverBg && bg.kind === "color", dur);
    const layers = (setInfo && setInfo.meta && setInfo.meta.layers) || {};
    fade(els.mid, front && !!setInfo && !!layers.mid, dur);
    fade(els.fg, (front || side) && !!setInfo && !!layers.fg, dur);
    fade(els.blur, front && bg.kind === "stage-blur", dur);
    fade(els.backBg, side && (bg.kind === "set" || bg.kind === "image"), dur);
    els.backColor.style.background = side && bg.kind !== "set" && bg.kind !== "image" ? (bg.kind === "color" ? bg.ref : "linear-gradient(135deg,#1d2430,#0d1117)") : els.backColor.style.background;
    fade(els.backColor, side && bg.kind !== "set" && bg.kind !== "image", dur);
    // the stage: a card on the other side in "side", full frame otherwise
    const stage = document.getElementById("stage");
    if (stage) {
      const [x, y, w] = PC().stageRect(side ? "side" : "full", st.pos);
      stage.style.transition = `transform ${dur}s cubic-bezier(.45,0,.25,1), border-radius ${dur}s`;
      stage.style.transform = side ? `translate(${x}px, ${y}px) scale(${w / 1920})` : "";
      stage.classList.toggle("pl-card", side);
    }
    // the natural camera: no engine, no model — the camera picture cropped into its window
    if (on && natural()) {
      if (L.running) { L.fadeTo = 0; L.fadeDur = 0; stop(true); }
      els.person.style.opacity = "0"; if (L.engine) L.engine.setOpacity(0);
      if (!ensureNat()) return;
      const cam = await ensureCamera();
      if (!cam) { fade(els.nat, false, 0); retrySoon(); return; }
      L.nat.setSource(L.video); L.nat.setParams(natParams());
      L.natFrom = L.natRect ? { rect: Object.assign({}, L.natRect), win: L.natWin.slice() } : null; L.tStart = performance.now(); L.tDur = dur * 1000;
      els.nat.style.opacity = "1"; L.natFadeTo = 1; L.natFadeDur = dur;
      natStart();
      return;
    }
    L.natFadeTo = 0; L.natFadeDur = dur;   // the cut-out (or nothing): the natural picture fades out and its loop stops
    if (!on || !natural()) { if (!L.natRunning && els.nat) els.nat.style.opacity = "0"; }
    // engine params for this look + background
    if (on) {
      if (!(await ensureEngine())) return;
      L.engine.setParams(lookParams());
      ensureSeg();
      L.flicker = (L.setMeta && L.setMeta.flicker) || 0;
      if (setInfo && setInfo.img.complete) L.engine.setBackground(setInfo.img, L.setMeta.mean);
      else L.engine.setBackground(null, bg.kind === "color" ? hex(bg.ref) : [0.22, 0.22, 0.26]);
      L.engine.setView(L.view);
      const fr = (L.look && L.look.framing) || {};
      L.reframer = new (PC().Reframer)(L.calm ? fr.tauCalm || 3 : fr.tau || 1.2, fr.deadzone == null ? 0.03 : fr.deadzone);
      const cam = await ensureCamera();
      if (!cam) { fade(els.person, false, 0); retrySoon(); return; }
      L.from = L.rect ? Object.assign({}, L.rect) : null; L.tStart = performance.now(); L.tDur = dur * 1000;
      els.person.style.opacity = "1"; L.fadeTo = 1; L.fadeDur = dur;
      start();
    } else {
      L.fadeTo = 0; L.fadeDur = dur;  // the loop fades him out on the GPU, then stops itself
      if (!L.running) els.person.style.opacity = "0";
      clearTimeout(retryTimer); if (els) els.err.classList.remove("on");
    }
  }
  const hex = (h) => { const m = String(h || "").replace("#", ""); const v = m.length === 3 ? m.split("").map((c) => c + c).join("") : m; return [0, 2, 4].map((i) => parseInt(v.substr(i, 2), 16) / 255 || 0); };

  // ---------------------------------------------------------------- loop
  function start() { if (L.running) return; L.running = true; L.last = 0; L.raf = requestAnimationFrame(tick); }
  function stop(keepStream) {
    L.running = false; cancelAnimationFrame(L.raf);
    if (keepStream === true) return;
    if (L.ownStream && L.stream && !L.enabled) { if (L.cam) L.cam.release(); else L.stream.getTracks().forEach((t) => t.stop()); L.stream = null; L.ownStream = false; }
  }
  // the result's frame + mask into the engine (P8 sync: that frame, never a newer one — except in lag mode)
  function takeResult(e, v, m) {
    const old = L.frameBm;
    if (m.frame && !L.lagMode) { L.frameBm = m.frame; e.setSource(m.frame); }
    else { if (m.frame) m.frame.close(); if (e.src !== v) { L.frameBm = null; e.setSource(v); } }
    e.setMask(m.data, m.w, m.h, m);
    L.oldBm = old && old !== L.frameBm ? old : null;
    L.resCap = m.cap; L.segN = (L.segN || 0) + 1;
    // Best (auto) too slow on this computer: Balanced from now on (status says so)
    // P12: the step down needs a SUSTAINED slow Best — the median of its last 45 frames over 30 ms — not one spike in a
    // running average (the owner's "Best was 79 ms" on an RTX 3050 that runs it in ≈ 18 ms); and only once the hand
    // detail pass, the costliest optional step, had its chance to switch itself off (segmenter-worker.js)
    const segMed = L.seg && L.seg.medianMs ? L.seg.medianMs() : (L.seg ? L.seg.ms : 0);
    if (L.seg && L.seg.auto && L.seg.model === "multiclass" && L.segN > 90 && segMed > 30 && !L.segDown) { L.segDown = "Best was " + Math.round(segMed) + " ms a frame here"; L.segTried = false; setTimeout(ensureSeg, 0); }
    if (L.seg && L.seg.lat) { const want = L.seg.lat > 48 && L.segN > 30; if (want !== !!L.lagMode && (want || L.seg.lat < 34)) { L.lagMode = want; if (L.engine) L.engine.setParams({ maskLag: want ? 1 : 0 }); } }
  }
  // the camera's frame clock drives the model: each new camera frame goes to the worker the moment it is decoded
  function feedSeg(v, now, meta) {
    if (!L.seg || !L.seg.worker) return;
    const cap = meta && meta.captureTime ? meta.captureTime : now;
    L.seg.run(v, now, cap);
  }
  function startRvfc() {
    const v = L.video; if (!v || !v.requestVideoFrameCallback || L.rvfcOn) return;
    L.rvfcOn = true; L.rvfc = true;
    const cb = (now, meta) => { if (!L.running || L.video !== v) { L.rvfcOn = false; L.rvfc = false; return; } feedSeg(v, now, meta); v.requestVideoFrameCallback(cb); };
    v.requestVideoFrameCallback(cb);
  }
  // a fresh result outside the animation tick: process + composite at once
  function drawFresh(now) {
    const e = L.engine, v = L.video;
    if (!e || !v || !L.pending || L.fadeTo === 0) return;
    const t0 = performance.now();
    takeResult(e, v, L.pending); L.pending = null;
    const ok = e.process();
    if (L.oldBm) { L.oldBm.close(); L.oldBm = null; }
    if (!ok) return;
    L.processed = true; L.lastFresh = now;
    if (L.rect) { e.setRect(L.rect); e.composite(); }
    noteLatency(t0);
  }
  function noteLatency(t0) {
    const t1 = performance.now();
    if (L.resCap != null) { const d = t1 - L.resCap; if (d > 0 && d < 2000) L.stats.e2e = L.stats.e2e ? L.stats.e2e * 0.9 + d * 0.1 : d; L.resCap = null; }
    L.stats.drawMs = (t1 - t0);
  }
  function tick(now) {
    if (!L.running) return;
    if (L.seg && L.seg.worker && !L.rvfcOn) startRvfc();
    L.raf = requestAnimationFrame(tick);
    const minDt = 1000 / (L.low ? 24 : L.fpsCap) - 1;
    if (L.last && now - L.last < minDt) return;
    const dt = L.last ? Math.min(0.2, (now - L.last) / 1000) : 1 / 30;
    L.last = now;
    const e = L.engine, v = L.video;
    if (!e || !v || v.readyState < 2) return;
    // fade in / out with the frame (a CSS transition would wait on a busy page; this never does)
    const op = e.opacity, step = L.fadeDur > 0 ? dt / L.fadeDur : 1;
    e.setOpacity(L.fadeTo > op ? Math.min(L.fadeTo, op + step) : Math.max(L.fadeTo, op - step));
    if (L.fadeTo === 0 && e.opacity <= 0) { e.composite(); stop(); return; }
    const t0 = performance.now();
    L.frame += 1;
    // the person model runs every frame when it is fast; a slow computer runs it every few frames (a mask a few
    // frames old still fills a white shirt) so the picture keeps its frame rate
    const segEvery = (L.low ? 2 : 1) * (L.seg && L.seg.worker ? 1 : Math.max(1, Math.ceil((L.seg ? L.seg.ms : 0) / 14)));
    // the matte and the picture are ONE moment: with the person model on, the engine processes the very frame the
    // model saw (the worker hands it back with its mask; the main-thread model runs on the current video frame) and
    // nothing in between — an older mask on a newer frame was the wall halo round a moving head and hand
    let fresh = !L.seg;
    if (L.seg && L.seg.worker) {
      // the worker is fed from the camera's own frame clock (requestVideoFrameCallback, below); a result that landed
      // during this tick is taken here
      if (!L.rvfc) feedSeg(v, now);
      const m = L.pending; L.pending = null;
      if (m) { takeResult(e, v, m); fresh = true; }
      L.stats.segMs = L.seg.ms;
    } else if (L.seg && L.frame % segEvery === 0) {
      const m = L.seg.run(v, now);
      if (m) { takeResult(e, v, m); fresh = true; }
      L.stats.segMs = L.seg.ms;
    }
    // slow computer (model run > ~1.5 frames): the newest camera frame with the last mask (choked where he moves)
    // rather than a picture that trails the camera
    if (L.lagMode && L.seg) { if (e.src !== v) { L.oldBm = L.frameBm; L.frameBm = null; e.setSource(v); } fresh = true; }
    if (!L.seg && e.src !== v) { if (L.frameBm) { L.frameBm.close(); L.frameBm = null; } e.setSource(v); }
    if (L.flicker) e.setParams({ lightStrength: (L.look.light.strength || 0) * (1 + L.flicker * (Math.sin(now / 170) * 0.6 + Math.sin(now / 53) * 0.4)) });
    // the model stalled (worker busy or failing for > 0.4 s): the live picture rather than a frozen one
    if (!fresh && L.seg && now - (L.lastFresh || (L.lastFresh = now)) > 400) { if (e.src !== v) { L.oldBm = L.frameBm; L.frameBm = null; e.setSource(v); } fresh = true; }
    else if (fresh) L.lastFresh = now;
    L.inTick = true;
    if (fresh) {
      const ok = e.process();
      if (L.oldBm) { L.oldBm.close(); L.oldBm = null; }   // uploaded: the frame before is free
      if (!ok) { L.inTick = false; return; }
    } else if (!L.processed) { L.inTick = false; return; }
    L.inTick = false;
    L.processed = true;
    if (L.frame % 30 === 7) checkPlateCam();
    // composition: target from the person's box, slow follow; during a layout change, an eased glide to it
    const st = e.stats();
    const bbox = L.autoFrame && st && st.bbox ? st.bbox : [0.3, 0.12, 0.7, 1.0];
    // Camera panel → Crop (cutout on too): the crop's rectangle fills the layout's window instead of the person framing
    const target = L.params && L.params.crop ? PC().cropPlacement(L.params.crop, v.videoWidth || 1280, v.videoHeight || 720, PC().cameraWindow(L.state))
      : PC().frameTarget(bbox, v.videoWidth || 1280, v.videoHeight || 720, L.state, L.look);
    let rect = L.reframer ? L.reframer.update(target, dt) : target;
    if (L.from && L.tDur > 0) {
      const k = Math.min(1, (now - L.tStart) / L.tDur);
      rect = PC().lerpRect(L.from, target, PC().easeInOut(k));
      if (k >= 1) { L.from = null; if (L.reframer) L.reframer.jump(target); }
    }
    L.rect = rect;
    e.setRect(rect);
    e.composite();
    if (fresh) noteLatency(t0);
    L.stats.ms = L.stats.ms * 0.9 + (performance.now() - t0) * 0.1;
    L.stats.fps = L.stats.fps * 0.9 + (1 / dt) * 0.1;
  }

  // ---------------------------------------------------------------- natural camera loop
  function natStart() { if (L.natRunning) return; L.natRunning = true; L.natLast = 0; L.natRaf = requestAnimationFrame(natTick); }
  function natStop() { L.natRunning = false; cancelAnimationFrame(L.natRaf); }
  // where the picture goes now: the crop (Camera panel → Crop) into the layout's window, eased (a preset / zoom / drag
  // change glides in a quarter second; a layout change takes the look's transition)
  // Smart look settings (Camera panel → Smart look; params.look) over the defaults
  function lookNow() { const SL = root.KhSmartLook; return Object.assign({}, SL ? SL.LOOK_DEFAULTS : { on: false }, (L.params && L.params.look) || {}); }
  // the Smart camera's zoom now: the last move eases from where it found the zoom (0 s = a cut) — smart-camera.js zoomAt
  function smartZoom(now) {
    const m = L.smart; if (!m || m.seq < 0) return 1;
    const k = m.ease > 0 ? Math.max(0, Math.min(1, (now - m.t0) / 1000 / m.ease)) : 1;
    return m.from + (m.to - m.from) * (k * k * (3 - 2 * k));
  }
  function natTarget(v) {
    const win = PC().cameraWindow(L.state || {}), vw = v.videoWidth || 1280, vh = v.videoHeight || 720;
    const crop = PC().normalizeCrop((L.params && L.params.crop) || "wide"), lk = lookNow();
    return { win, rect: PC().cropPlacement(crop, vw, vh, win), radius: PC().windowRadius(L.state || {}), vw, vh, lk,
      stab: !!(lk.on && lk.stabilize && root.KhSmartLook) };
  }
  function natTick(now) {
    if (!L.natRunning) return;
    L.natRaf = requestAnimationFrame(natTick);
    const minDt = 1000 / (L.low ? 24 : L.fpsCap) - 1;
    if (L.natLast && now - L.natLast < minDt) return;
    const dt = L.natLast ? Math.min(0.2, (now - L.natLast) / 1000) : 1 / 30;
    L.natLast = now;
    const n = L.nat, v = L.video;
    if (!n || !v || v.readyState < 2) return;
    const op = n.opacity, step = L.natFadeDur > 0 ? dt / L.natFadeDur : 1;
    n.setOpacity(L.natFadeTo > op ? Math.min(L.natFadeTo, op + step) : Math.max(L.natFadeTo, op - step));
    if (L.natFadeTo === 0 && n.opacity <= 0) { n.render(); natStop(); return; }
    const t0 = performance.now();
    const tg = natTarget(v);
    if (!L.natReframer) L.natReframer = new (PC().Reframer)(0.25, 0);
    let rect = L.natReframer.update(tg.rect, dt), win = tg.win;
    if (L.natFrom && L.tDur > 0) {
      const k = PC().easeInOut(Math.min(1, (now - L.tStart) / L.tDur));
      rect = PC().lerpRect(L.natFrom.rect, tg.rect, k);
      win = L.natFrom.win.map((x, i) => x + (tg.win[i] - x) * k);
      if (k >= 1) { L.natFrom = null; L.natReframer.jump(tg.rect); }
    }
    L.natRect = rect; L.natWin = win;
    // the Smart camera's punch-in (a cut stays a cut: applied after the glide) and the stabilizer's 3 % margin
    let z = smartZoom(now) * (tg.stab ? root.KhSmartLook.Stabilizer.ZOOM : 1);
    let sdx = 0, sdy = 0;
    if (tg.stab) {
      if (!L.stab) L.stab = new root.KhSmartLook.Stabilizer();
      const c = L.stab.update(v, dt), S = root.KhSmartLook.Stabilizer, k = rect.w * z / tg.vw;
      L.stabCor = [c[0] * tg.vw / S.SW, c[1] * tg.vh / S.SH]; sdx = L.stabCor[0] * k; sdy = L.stabCor[1] * k;
    } else if (L.stab) { L.stab = null; L.stabCor = [0, 0]; }
    // Pro camera 3: the virtual operator — a little zoom for room, the face followed (spring + dead-zone, headroom),
    // the zoom kept in the source's resolution budget (pro_camera.py, the export does the same)
    const SLk = root.KhSmartLook, fol = !!(SLk && SLk.FaceFollow && tg.lk.on && tg.lk.follow);
    if (fol) z *= Math.max(1, +tg.lk.followZoom || 1.08);
    if (SLk && SLk.zoomBudget && tg.lk.zoomCap) z = Math.min(z, SLk.zoomBudget(tg.vw, rect.w));
    if (fol && L.meter && L.meter.stats && L.meter.stats.face && !L.natFrom) {
      if (!L.follow) L.follow = new SLk.FaceFollow();
      const f = L.meter.stats.face.slice();
      if (mirrorNow()) f[0] = 1 - f[0];                  // the meter reads the camera unmirrored
      const fo = L.follow.update(f, PC().zoomPlacement(rect, win, z, 0, 0), win, dt);
      sdx += fo[0]; sdy += fo[1]; L.face = f;
    } else if (!fol) { L.follow = null; }
    if (z > 1.0001 || sdx || sdy) rect = PC().zoomPlacement(rect, win, z, sdx, sdy);
    L.natRect = rect;
    // Smart look: exposure / white balance from the face in the crop's head area (smoothed)
    if (n.setLook) {
      n.setLook(tg.lk);
      if (tg.lk.on) {
        if (!L.meter) L.meter = new root.KhSmartLook.Meter();
        const kk = tg.vw / rect.w, src = { x: (win[0] - rect.x) * kk, y: (win[1] - rect.y) * kk, w: win[2] * kk, h: win[3] * kk };
        if (mirrorNow()) src.x = tg.vw - src.x - src.w;   // the meter reads the camera unmirrored
        n.setStats(L.meter.update(v, now, src, tg.vw, tg.vh));
      }
    }
    // Pro camera 4: the face box (the meter's) in window fractions for the subject light
    if (n.setFace) {
      const SLf = root.KhSmartLook, st = L.meter && L.meter.stats;
      if (SLf && SLf.faceInWindow && tg.lk.on && +tg.lk.subject > 0 && st && st.face) {
        const f = st.face.slice(); if (mirrorNow()) f[0] = 1 - f[0];
        n.setFace(SLf.faceInWindow(f, rect, win));
      } else n.setFace(null);
    }
    n.setPlacement(rect, win, tg.radius);
    n.render();
    L.stats.ms = L.stats.ms * 0.9 + (performance.now() - t0) * 0.1;
    L.stats.fps = L.stats.fps * 0.9 + (1 / dt) * 0.1;
  }

  // the live presenter feed (Camera panel / hotkeys → POST /live/presenter/set): a long poll of its own, so a switch
  // never touches the beat feed (the prompter, the take's beat events)
  async function poll() {
    L.polling = true;
    for (;;) {
      try {
        const r = await fetch(`/live/presenter/wait?since=${L.liveSeq}&timeout=20`, { cache: "no-store" });
        const j = await r.json();
        if (j && j.presenter) API.onLive({ presenter: j.presenter });
        if (j && j.presenter && j.presenter.seq < L.liveSeq) L.liveSeq = -1; // the server restarted: take its state
      } catch (_) { await new Promise((res) => setTimeout(res, 2000)); }
    }
  }

  // ---------------------------------------------------------------- inputs
  function setLow(low) {
    low = !!low;
    if (low === L.low) return;
    L.low = low;
    if (L.engine) L.engine.resizeProc(low ? 480 : 640, low ? 270 : 360);
    if (L.engine) ensureSeg();
  }
  const API = {
    init(meta) {
      const pm = (meta && meta.presenter) || {};
      L.meta = pm; L.calm = !!pm.calm;
      if (!L.state || !L.override) L.state = Object.assign({}, pm.initial || PC().initialState({}));
      if (pm.plate && !L.plate) setPlateUrl(pm.plate);
      if (L.pendingLive) { const s = L.pendingLive; L.pendingLive = null; API.onLive(s); }
      if (!L.polling) poll();
      return API.status();
    },
    // a beat was shown: its video.yaml keys (beat payload) apply from now on
    onBeat(n, slide) {
      if (!L.state) API.init({});
      const spec = PC().beatSpec(slide || {});
      if (slide && String(slide.presenter || "") === "hidden") spec.layout = "off";
      if (Object.keys(spec).length) { L.state = PC().applySpec(L.state, spec); L.override = null; applyState(true); }
    },
    // the live feed (every stage page): {presenter: {seq, enabled, spec, view, params, plate, autoFrame}}
    onLive(s) {
      if (!L.state || !PC().presets().length) { L.pendingLive = s; return; } // before init: applied when it runs
      const p = s && s.presenter;
      if (!p || p.seq === L.liveSeq) return;
      L.liveSeq = p.seq;
      let changed = false;
      if (p.enabled !== undefined && !!p.enabled !== L.enabled) { L.enabled = !!p.enabled; changed = true; }
      if (p.params && JSON.stringify(p.params) !== JSON.stringify(L.params)) { L.params = Object.assign({}, p.params); changed = true; if (L.engine && !natural()) ensureSeg(); if (L.nat) L.nat.setParams(natParams()); }
      if (p.view && p.view !== L.view) { L.view = p.view; if (L.engine) L.engine.setView(L.view); }
      if (p.autoFrame !== undefined) L.autoFrame = !!p.autoFrame;
      if (p.camera && typeof p.camera === "object" && JSON.stringify(p.camera) !== JSON.stringify(L.camCfg)) {
        L.camCfg = Object.assign({}, p.camera);
        if (L.cam && L.cam.live()) L.cam.open(L.camCfg).catch(() => {}); // a stand-alone stage follows the Studio's camera
      }
      // a Smart camera move (Camera panel / Alt+Z): ease to its zoom from wherever the zoom is now
      if (p.smart && p.smart.seq != null && p.smart.seq !== L.smart.seq) { const now = performance.now(); L.smart = { seq: p.smart.seq, from: smartZoom(now), to: +p.smart.zoom || 1, t0: now, ease: +p.smart.ease || 0 }; }
      if (p.plate !== undefined && p.plate !== L.plate) setPlateUrl(p.plate);
      if (p.spec && JSON.stringify(p.spec) !== JSON.stringify(L.override)) {
        L.override = p.spec; L.state = PC().applySpec(L.state || PC().initialState({}), p.spec); changed = true;
      }
      if (changed) applyState(true);
    },
    setEnabled(on) { L.enabled = !!on; return applyState(true); },
    setSpec(spec) { L.override = spec; L.state = PC().applySpec(L.state || PC().initialState({}), spec || {}); return applyState(true); },
    setParams(p) {
      const was = natural();
      L.params = Object.assign({}, L.params, p || {});
      if (L.nat) L.nat.setParams(natParams());
      if (was !== natural()) return applyState(true);   // Background removal switched: the other engine takes over
      if (L.engine && L.state && !natural()) { L.engine.setParams(lookParams()); ensureSeg(); }
    },
    setView(v) { L.view = v || "cutout"; if (L.engine) L.engine.setView(L.view); },
    setSmart(m) { const now = performance.now(); L.smart = { seq: m && m.seq != null ? m.seq : L.smart.seq + 1, from: smartZoom(now), to: +(m && m.zoom) || 1, t0: now, ease: +(m && m.ease) || 0 }; },
    setLow,
    guides(on) { build(); els.guides.classList.toggle("on", !!on && !capture); },
    setPlate: setPlateUrl,
    // Test camera picked another camera (or Retry): drop the current stream and open the camera again
    async restartCamera() {
      if (L.ownStream && L.stream) L.stream.getTracks().forEach((t) => t.stop());
      L.stream = null; L.ownStream = false; clearError();
      if (L.running) stop(true);
      return applyState(false);
    },
    // Calibrate room: ~24 frames of the empty room at the processing size → the plate (mean) as a PNG data URL; the
    // per-pixel sensor noise σ (each frame's brightness matched first, smoothed 5×5) goes to the engine and to
    // L.calNoise (grey PNG, σ × 4) / L.calInfo {luma, noise, dark} for the Camera panel to save beside the plate
    async calibrate(frames, opts) {
      if (!(await ensureEngine()) || !(await ensureCamera())) throw new Error(L.error || "no camera");
      const v = L.video, w = 640, h = 360, c = document.createElement("canvas"); c.width = w; c.height = h;
      const g = c.getContext("2d", { willReadFrequently: true }), acc = new Float32Array(w * h * 3);
      const n = frames || 24, lum = [], means = [], raws = [];
      let person = 0, personFrames = 0;
      for (let i = 0; i < n; i++) {
        await new Promise((r) => (v.requestVideoFrameCallback ? v.requestVideoFrameCallback(() => r()) : setTimeout(r, 34)));
        if (opts && opts.spacingMs) await new Promise((r) => setTimeout(r, opts.spacingMs));
        // someone still in the picture? the person model's share of the frame while scanning
        const st = L.engine.stats && L.engine.stats();
        if (L.seg && st && st.coverage != null) { person = Math.max(person, st.coverage); if (st.coverage > 0.03) personFrames += 1; }
        if (opts && opts.onProgress) opts.onProgress((i + 1) / n);
        g.drawImage(v, 0, 0, w, h);
        const d = g.getImageData(0, 0, w, h).data, y = new Float32Array(w * h);
        if (opts && opts.median) raws.push(new Uint8Array(d.buffer.slice(0)));
        let m = 0;
        for (let k = 0, j = 0, q = 0; k < d.length; k += 4, j += 3, q++) {
          acc[j] += d[k]; acc[j + 1] += d[k + 1]; acc[j + 2] += d[k + 2];
          y[q] = (d[k] * 0.299 + d[k + 1] * 0.587 + d[k + 2] * 0.114) / 255; m += y[q];
        }
        lum.push(y); means.push(m / (w * h));
      }
      const out = g.createImageData(w, h);
      const ym = new Float32Array(w * h);
      for (let k = 0, j = 0, q = 0; k < out.data.length; k += 4, j += 3, q++) {
        out.data[k] = acc[j] / n; out.data[k + 1] = acc[j + 1] / n; out.data[k + 2] = acc[j + 2] / n; out.data[k + 3] = 255;
        ym[q] = (acc[j] * 0.299 + acc[j + 1] * 0.587 + acc[j + 2] * 0.114) / n / 255;
      }
      // Scan background: the per-pixel MEDIAN of the frames (someone walking through for a moment, a flicker, a
      // passing shadow are not in it), each frame's brightness matched first
      if (opts && opts.median && raws.length >= 5) {
        const m = raws.length, col = new Uint8Array(m), mid = m >> 1, gn = means.map((x) => (x > 1e-4 ? means.reduce((a, b) => a + b, 0) / n / x : 1));
        for (let k = 0; k < out.data.length; k += 4) for (let ch = 0; ch < 3; ch++) {
          for (let f = 0; f < m; f++) col[f] = Math.min(255, raws[f][k + ch] * gn[f]);
          col.sort(); out.data[k + ch] = col[mid];
        }
      }
      g.putImageData(out, 0, 0);
      // noise σ per pixel: residual of each frame against the mean, after matching that frame's overall brightness
      const mAll = means.reduce((a, b) => a + b, 0) / n, sq = new Float32Array(w * h);
      // the key compares 3×3 means, so the noise of a 3×3 mean is what is measured (a webcam's noise is spatially
      // correlated: its 3×3 mean is far noisier than σ/3), stored white-noise-equivalent (× 3) like matting.plate_noise
      const res = new Float32Array(w * h), r1 = new Float32Array(w * h);
      for (let i = 0; i < n; i++) {
        const gn = means[i] > 1e-4 ? mAll / means[i] : 1, y = lum[i];
        for (let q = 0; q < w * h; q++) res[q] = y[q] * gn - ym[q];
        for (let yy = 0; yy < h; yy++) for (let x = 0; x < w; x++) { const q = yy * w + x; r1[q] = (res[q - (x > 0 ? 1 : 0)] + res[q] + res[q + (x < w - 1 ? 1 : 0)]) / 3; }
        for (let yy = 0; yy < h; yy++) for (let x = 0; x < w; x++) { const q = yy * w + x; const e = (r1[q - (yy > 0 ? w : 0)] + r1[q] + r1[q + (yy < h - 1 ? w : 0)]) / 3; sq[q] += e * e; }
      }
      const sd = new Float32Array(w * h); for (let q = 0; q < w * h; q++) sd[q] = 3 * Math.sqrt(sq[q] / Math.max(1, n - 1));
      const sm = new Float32Array(w * h), R = 2;   // 5×5 box (separable) so one lucky pixel is never a hole in the key
      const tmp = new Float32Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0, cnt = 0; for (let dx = -R; dx <= R; dx++) { const xx = x + dx; if (xx >= 0 && xx < w) { s += sd[y * w + xx]; cnt++; } } tmp[y * w + x] = s / cnt; }
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0, cnt = 0; for (let dy = -R; dy <= R; dy++) { const yy = y + dy; if (yy >= 0 && yy < h) { s += tmp[yy * w + x]; cnt++; } } sm[y * w + x] = Math.max(0.004, s / cnt); }
      const nc = document.createElement("canvas"); nc.width = w; nc.height = h;
      const ng = nc.getContext("2d"), nd = ng.createImageData(w, h);
      const sorted = Array.from(sm).sort((a, b) => a - b), med = sorted[sorted.length >> 1];
      for (let q = 0, k = 0; q < w * h; q++, k += 4) { const e = Math.min(255, Math.round(sm[q] * 4 * 255)); nd.data[k] = nd.data[k + 1] = nd.data[k + 2] = e; nd.data[k + 3] = 255; }
      ng.putImageData(nd, 0, 0);
      L.calNoise = nc.toDataURL("image/png");
      const drift = means.length > 2 ? Math.abs(Math.log2(Math.max(1e-3, means[means.length - 1]) / Math.max(1e-3, means[0]))) : 0;
      L.calInfo = { luma: +mAll.toFixed(3), noise: +med.toFixed(4), dark: mAll < 0.22 || med / Math.max(mAll, 1e-3) > 0.08,
        person: +person.toFixed(3), personFrames, frames: n, exposureDrift: +drift.toFixed(3), at: Date.now(), cam: camNow() };
      L.plateMeta = { cam: L.calInfo.cam }; L.plateWhy = ""; if (L.engine.setPlateStale) L.engine.setPlateStale("");
      L.engine.setPlate(c); L.engine.setNoise(nc); L.engine.reset();
      // the layer has a plate from now on (status().plate): the server's plate URL arrives a moment later with the
      // state push and replaces this one — until then the Camera panel would read "no scan" and say "Scan background"
      // again right after "Background saved ✓"
      const du = c.toDataURL("image/png"); L.plate = du;
      return du;
    },
    // segTrust auto-tune (Camera panel, after Scan background): what the key and the person model disagree on, now
    tuneTrust() {
      const e = L.engine; if (!e || !e.lastKm || !root.KhCutout || !root.KhCutout.tuneTrust) return null;
      let base = 0.85; try { base = root.KhCutout.paramsFromLook(PC().resolveLook(L.state.look), L.setMeta).segTrust; } catch (_) {}
      return root.KhCutout.tuneTrust(e.lastKm, base);
    },
    gateInfo() { return L.engine ? L.engine.gateInfo || null : null; },
    status() {
      return { enabled: L.enabled, state: L.state ? Object.assign({}, L.state) : null, running: L.running || L.natRunning, view: L.view, low: L.low,
        model: L.seg ? "on" : L.segFailed ? "unavailable" : L.segTried ? "loading" : "not loaded", plate: !!L.plate,
        scanStale: !!(L.plate && L.engine && L.engine.plateStale), scanWhy: L.plate && L.engine && L.engine.plateStale ? ((L.engine.roomInfo && L.engine.roomInfo.scan && L.engine.roomInfo.scan.reason) || L.plateWhy || "") : "",
        room: L.engine && L.engine.room ? L.engine.room() : null, lift: L.seg && L.seg.lift ? L.seg.lift : null, calInfo: L.calInfo || null, fps: Math.round(L.stats.fps),
        ms: +L.stats.ms.toFixed(1), segMs: +(L.stats.segMs || 0).toFixed(1), segModel: L.seg ? L.seg.model || "" : "", segGpu: L.seg ? L.seg.delegate || "" : "",
        segDown: L.segDown || "", noGpu: L.seg && L.seg.noGpu ? L.seg.noGpu : "", detail: !!(L.seg && L.seg.detail),
        segSteps: L.seg && L.seg.steps ? Object.assign({}, L.seg.steps, { draw: +(L.stats.drawMs || 0).toFixed(1) }) : null, face: !!(L.seg && L.seg.faceOn), detailOff: !!(L.seg && L.seg.detailOff),
        latency: +(L.stats.e2e || 0).toFixed(0), lagMode: !!L.lagMode, error: L.error || "", calm: L.calm,
        // where the presenter is on the frame: the cut-out's rect, or the natural camera's window
        rect: natural() ? (L.natWin && L.natRunning ? { x: L.natWin[0], y: L.natWin[1], w: L.natWin[2], h: L.natWin[3] } : null) : L.rect,
        bbox: L.engine && L.engine.stats() ? L.engine.stats().bbox : null, noPerson: !!(L.engine && L.engine.noPerson), cameraError: L.camError || null,
        visible: natural() ? (L.natWin ? +PC().visibleFraction({ x: L.natWin[0], y: L.natWin[1], w: L.natWin[2], h: L.natWin[3] }).toFixed(3) : 0) : (L.rect ? +PC().visibleFraction(L.rect).toFixed(3) : 0),
        opacity: natural() ? (L.nat ? +L.nat.opacity.toFixed(2) : 0) : (L.engine ? +L.engine.opacity.toFixed(2) : 0),
        natural: natural(), natRunning: L.natRunning, natKind: L.nat ? L.nat.kind : "", natRect: L.natRect, natWin: L.natWin,
        crop: PC().normalizeCrop((L.params && L.params.crop) || "wide"), smartZoom: +smartZoom(performance.now()).toFixed(3),
        look: L.nat && L.nat.look ? Object.assign({}, L.nat.look) : null, lookStats: L.nat && L.nat.stats ? L.nat.stats : null, stab: L.stabCor.map((x) => +x.toFixed(2)),
        camera: L.stream && L.stream.getVideoTracks()[0] ? Object.assign({ label: L.stream.getVideoTracks()[0].label, state: L.stream.getVideoTracks()[0].readyState }, L.stream.getVideoTracks()[0].getSettings()) : null,
        lamp: !!(L.engine && L.engine.lampOn && !natural() && L.engine.lampOn()), roomY: L.engine && L.engine.roomY != null ? +L.engine.roomY.toFixed(3) : null,
        camSize: L.video ? [L.video.videoWidth || 0, L.video.videoHeight || 0] : null };
    },
    _L: L,
  };
  root.KhPresenterLayer = API;
  // the stage page initialises the layer once the slides are loaded. If that never happens (the beats request failed,
  // the stage page broke on a slide), the camera must still follow the Camera panel: initialise on our own.
  if (q.get("thumb") !== "1" && q.get("presenter") !== "0") {
    const selfInit = () => setTimeout(async () => {
      if (L.state) return;
      try { if (!PC().presets().length) await PC().loadPresets(); if (!L.state) API.init({}); }
      catch (e) { showError(PC().cameraErrorInfo({ name: "PresetsError", message: "the presenter looks did not load: " + e.message })); }
    }, 6000);
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", selfInit, { once: true }); else selfInit();
  }
})(window);
