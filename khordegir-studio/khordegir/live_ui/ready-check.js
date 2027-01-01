/* "Ready to record?" — a quick pre-check before a take, and a live health light while recording.

   Record → Ready to record? (Alt+R) opens a card that looks at the camera and listens to the mic, live:
     · Framing — your face found (skin), centred, with sensible headroom, not too small
     · Focus   — the face (or the centre) is sharp, not soft / smeared / a dirty lens
     · Light   — the face is bright enough, not blown out, no strong light behind you
     · Mic     — the mic sends sound, your voice reaches a good level, no clipping, the room is quiet enough
   Each row is green (ok) / amber (worth fixing) / red (fix it first) with one plain sentence on what to do.
   "Record now" starts the take (the 3-2-1 countdown as usual).

   While recording, the footer shows a small health light (#recHealth): green, amber or red, its tooltip names the
   problem — the mic clipping or silent, the picture too dark, you out of the frame, the camera frozen or unplugged.

   Nothing here changes the take; it only looks. The analysis is pure (Node-testable): window.KhReadyCheck.analyzeFrame /
   analyzeMic / combine. Browser: window.KhReadyCheck · Node: module.exports. */
(function (root) {
  "use strict";
  const FW = 320, FH = 180;                           // the frame size the checks read
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const RANK = { ok: 0, info: 0, warn: 1, bad: 2 };
  const worst = (a, b) => (RANK[b] > RANK[a] ? b : a);

  // ------------------------------------------------------------------ camera frame → framing, focus, light
  // rgba: Uint8(Clamped)Array w×h×4. Skin = YCbCr box (works across skin tones under normal light); the face = the
  // skin in the upper 75 % of the picture (hands lower down do not move it).
  function analyzeFrame(d, w, h) {
    const n = w * h, Y = new Float32Array(n), skin = new Uint8Array(n);
    let clipAll = 0;
    for (let i = 0, k = 0; i < n; i++, k += 4) {
      const r = d[k], g = d[k + 1], b = d[k + 2];
      const y = 0.299 * r + 0.587 * g + 0.114 * b; Y[i] = y;
      const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b, cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
      skin[i] = cb >= 77 && cb <= 127 && cr >= 137 && cr <= 173 && y > 35 && y < 250 ? 1 : 0;
      if (y >= 250) clipAll++;
    }
    // the face: skin rows / columns in the upper 75 %; a row counts when at least 2 % of it is skin
    const yMax = Math.floor(h * 0.75), rowMin = Math.max(2, Math.round(w * 0.02));
    let sx = 0, sy = 0, sn = 0, top = -1, bottom = -1;
    for (let y = 0; y < yMax; y++) {
      let rc = 0;
      for (let x = 0; x < w; x++) if (skin[y * w + x]) { rc++; sx += x; sy += y; sn++; }
      if (rc >= rowMin) { if (top < 0) top = y; bottom = y; }
    }
    const faceFound = sn >= n * 0.003 && top >= 0;
    let face = null;
    if (faceFound) {
      const cx = sx / sn;
      // the face's width: the skin columns within ±25 % of the picture around the centroid
      let l = w, r = -1;
      for (let x = Math.max(0, Math.floor(cx - w * 0.25)); x < Math.min(w, Math.ceil(cx + w * 0.25)); x++) {
        let cc = 0; for (let y = top; y <= bottom; y++) if (skin[y * w + x]) cc++;
        if (cc >= Math.max(2, (bottom - top + 1) * 0.1)) { if (x < l) l = x; r = x; }
      }
      if (r < l) { l = Math.max(0, Math.floor(cx - 4)); r = Math.min(w - 1, Math.ceil(cx + 4)); }
      face = { cx: cx / w, cy: sy / sn / h, top: top / h, bottom: (bottom + 1) / h, left: l / w, right: (r + 1) / w };
    }
    // ---- framing
    let framing;
    if (!face) framing = { state: "warn", msg: "No face found — sit in front of the camera, facing it (or turn on more light)." };
    else {
      const fh = face.bottom - face.top;
      if (face.top < 0.02 && fh < 0.7) framing = { state: "bad", msg: "Your head is cut off at the top — tilt the camera down a little or sit lower." };
      else if (face.cx < 0.3) framing = { state: "warn", msg: "You are off to the side — move right a little (or turn the camera) so you sit nearer the middle." };
      else if (face.cx > 0.7) framing = { state: "warn", msg: "You are off to the side — move left a little (or turn the camera) so you sit nearer the middle." };
      else if (face.top > 0.3) framing = { state: "warn", msg: "Too much room above your head — raise the camera to eye level or sit closer." };
      else if (fh < 0.14) framing = { state: "warn", msg: "You are small in the picture — sit closer to the camera." };
      else framing = { state: "ok", msg: "Well framed — your face is centred with good headroom." };
    }
    // ---- focus: mean |Laplacian| over the face (or the centre), relative to its contrast
    const box = face ? [face.left, face.top, face.right, Math.min(1, face.bottom)] : [0.3, 0.2, 0.7, 0.7];
    const x0 = Math.max(1, Math.floor(box[0] * w)), x1 = Math.min(w - 1, Math.ceil(box[2] * w)), y0 = Math.max(1, Math.floor(box[1] * h)), y1 = Math.min(h - 1, Math.ceil(box[3] * h));
    let lap = 0, ln = 0, ysum = 0, y2 = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = y * w + x, v = Y[i];
      lap += Math.abs(4 * v - Y[i - 1] - Y[i + 1] - Y[i - w] - Y[i + w]); ln++; ysum += v; y2 += v * v;
    }
    const sharp = ln ? lap / ln : 0, sd = ln ? Math.sqrt(Math.max(0, y2 / ln - (ysum / ln) ** 2)) : 0;
    let focus;
    if (sd < 4) focus = { state: "info", msg: "Too little detail to judge the focus.", sharp: +sharp.toFixed(2) };
    else if (sharp < 1.6) focus = { state: "warn", msg: "The picture looks soft — wipe the lens, or let the camera refocus (tap your face on a phone camera).", sharp: +sharp.toFixed(2) };
    else focus = { state: "ok", msg: "Sharp.", sharp: +sharp.toFixed(2) };
    // ---- light: the face's brightness, highlights, light behind you
    let fsum = 0, fn = 0, fclip = 0, bsum = 0, bn = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const v = Y[y * w + x], inF = x >= x0 && x < x1 && y >= y0 && y < y1;
      if (inF) { fsum += v; fn++; if (v >= 250) fclip++; } else { bsum += v; bn++; }
    }
    const fl = fn ? fsum / fn / 255 : 0, bl = bn ? bsum / bn / 255 : 0, fc = fn ? fclip / fn : 0;
    let light;
    if (fl < 0.18) light = { state: "bad", msg: "Too dark — put a lamp or a window in front of you (not behind)." };
    else if (face && bl - fl > 0.25) light = { state: "warn", msg: "Strong light behind you — turn to face the window or lamp, or close the curtain behind you." };
    else if (fl < 0.3) light = { state: "warn", msg: "A bit dark — more light on your face will look much better (and less grainy)." };
    else if (fc > 0.12 || fl > 0.86) light = { state: "warn", msg: "Too bright on your face — move the lamp back or dim it." };
    else light = { state: "ok", msg: "Good light on your face." };
    Object.assign(light, { face: +fl.toFixed(3), background: +bl.toFixed(3), clipped: +(clipAll / n).toFixed(3) });
    return { framing, focus, light, face };
  }

  // ------------------------------------------------------------------ mic → level, clipping, noise
  // samples: [{t, db (voice RMS dBFS), peak (dBFS)}] over the last seconds; clips = the meter's clip count since start
  function analyzeMic(samples, clips) {
    const s = (samples || []).filter((x) => x && isFinite(+x.db));
    if (!s.length) return { state: "info", msg: "Listening… say a sentence as you will in the video." };
    const dbs = s.map((x) => +x.db).sort((a, b) => a - b), q = (p) => dbs[Math.min(dbs.length - 1, Math.floor(p * dbs.length))];
    const floor = q(0.1), loud = Math.max(...s.map((x) => (isFinite(+x.peak) ? +x.peak : +x.db))), dur = s.length > 1 ? s[s.length - 1].t - s[0].t : 0;
    const speechFrames = s.filter((x) => +x.db > Math.max(floor + 12, -50)).length;
    const out = { floor: +floor.toFixed(1), peak: +loud.toFixed(1) };
    if (q(0.95) < -75) return Object.assign(out, { state: "bad", msg: "No sound from the microphone — check it is plugged in, not muted, and picked in Record → Devices." });
    if (clips > 0 || loud > -1) return Object.assign(out, { state: "bad", msg: "The mic is clipping — lower its gain (or move it a little away) until your loudest words peak around -6 dBFS." });
    if (speechFrames < 6) return Object.assign(out, { state: dur > 6 ? "warn" : "info", msg: "Listening… say a sentence as you will in the video." });
    if (loud < -24) return Object.assign(out, { state: "warn", msg: `Your voice is quiet (peaks ≈ ${Math.round(loud)} dBFS) — raise the mic gain or move it closer. Aim for -12 to -6.` });
    if (floor > -45) return Object.assign(out, { state: "warn", msg: `The room is noisy (≈ ${Math.round(floor)} dBFS between words) — a fan, traffic, a computer? Quieter is better.` });
    return Object.assign(out, { state: "ok", msg: `Good level (peaks ≈ ${Math.round(loud)} dBFS), quiet room.` });
  }

  // the rows → one light: green (all ok / info), amber (a warning), red (a red row)
  function combine(rows) {
    let st = "ok";
    for (const r of Object.values(rows || {})) if (r && r.state) st = worst(st, r.state);
    return { state: st, light: st === "bad" ? "red" : st === "warn" ? "amber" : "green" };
  }

  // a frozen camera: the same picture (mean |diff| < 0.25 levels) for ≥ 3 s
  class FreezeWatch {
    constructor() { this.prev = null; this.since = 0; }
    update(d, now) {
      if (!this.prev || this.prev.length !== d.length) { this.prev = d.slice(); this.since = now; return false; }
      let s = 0; for (let k = 0; k < d.length; k += 16) s += Math.abs(d[k] - this.prev[k]) + Math.abs(d[k + 1] - this.prev[k + 1]);
      const moved = s / (d.length / 8) > 0.25;
      this.prev = d.slice();
      if (moved) this.since = now;
      return now - this.since >= 3000;
    }
  }

  const API = { analyzeFrame, analyzeMic, combine, FreezeWatch, FW, FH };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }

  // ================================================================== browser UI
  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const R = { el: null, timer: 0, video: null, ownCam: null, c: null, g: null, mic: [], clips0: 0, ownMeter: false, rows: null,
    health: { timer: 0, video: null, c: null, g: null, freeze: null, mic: [], clips0: 0, silentSince: 0, last: null } };

  function readFrame(st, video) {
    if (!video || !(video.videoWidth > 0) || video.readyState < 2) return null;
    if (!st.c) { st.c = document.createElement("canvas"); st.c.width = FW; st.c.height = FH; st.g = st.c.getContext("2d", { willReadFrequently: true }); }
    try { st.g.drawImage(video, 0, 0, FW, FH); return st.g.getImageData(0, 0, FW, FH).data; } catch (_) { return null; }
  }
  // the camera the take uses: the Camera panel's, the recording's picture-in-picture camera, or (pre-check only) our own
  function takeCamera() {
    const P = root.KhPresenterPanel;
    if (P && P.on && P.on() && P.stream && P.stream()) return P.stream();
    const c = S().recCam; if (c && c.getVideoTracks && c.getVideoTracks().some((t) => t.readyState === "live")) return c;
    return null;
  }
  const camWanted = () => { const pr = S().prefs ? S().prefs() : {}; return !!((root.KhPresenterPanel && root.KhPresenterPanel.on && root.KhPresenterPanel.on()) || (pr.cam && !pr.visualsOff)); };
  async function cameraForCheck() {
    const s = takeCamera(); if (s) return s;
    if (!camWanted()) return null;
    if (R.ownCam && R.ownCam.getVideoTracks().some((t) => t.readyState === "live")) return R.ownCam;
    // the ONE shared camera (Camera panel / camera-source.js) — never a second open of the same camera
    const pn = root.KhPresenterPanel;
    if (pn && pn.ensureStream && pn.camera) { try { return await pn.ensureStream(); } catch (_) { return null; } }
    const pr = S().prefs ? S().prefs() : {};
    try { R.ownCam = await navigator.mediaDevices.getUserMedia({ video: { deviceId: pr.camDev ? { ideal: pr.camDev } : undefined, width: { ideal: 1280 }, height: { ideal: 720 } } }); }
    catch (_) { R.ownCam = null; }
    return R.ownCam;
  }
  function micSample(list, now) {
    const m = S().meter; if (!m || m.voiceDb == null || now - (m.last || 0) > 1000) return;
    list.push({ t: now / 1000, db: m.voiceDb, peak: m.peakDb });
    while (list.length && list[0].t < now / 1000 - 12) list.shift();
  }

  function css() {
    if ($("readyCheckCss")) return;
    const st = document.createElement("style"); st.id = "readyCheckCss";
    st.textContent = `
    #readyCheck { position: fixed; left: 50%; top: 64px; transform: translateX(-50%); width: 520px; max-width: calc(100vw - 32px); z-index: 950;
      background: var(--k-panel, #16181d); color: var(--k-text, #eee); border: 1px solid var(--k-line-strong, #333); border-radius: 14px;
      box-shadow: 0 18px 50px rgba(0,0,0,.5); font: 13px/1.4 Inter, system-ui, sans-serif; }
    #readyCheck header { display: flex; align-items: center; gap: 8px; padding: 12px 14px; border-bottom: 1px solid var(--k-line-strong, #333); font-weight: 650; font-size: 15px; }
    #readyCheck header .x { margin-left: auto; background: none; border: 0; color: inherit; font-size: 20px; cursor: pointer; }
    #readyCheck .rc-body { display: grid; grid-template-columns: 200px 1fr; gap: 12px; padding: 12px 14px; }
    #readyCheck video { width: 200px; aspect-ratio: 16 / 9; background: #000; border-radius: 8px; object-fit: cover; transform: scaleX(-1); }
    #readyCheck .rc-nocam { width: 200px; aspect-ratio: 16 / 9; border-radius: 8px; background: #0d0f12; display: grid; place-items: center; opacity: .7; font-size: 12px; text-align: center; padding: 6px; box-sizing: border-box; }
    #readyCheck ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
    #readyCheck li { display: grid; grid-template-columns: 14px 1fr; gap: 8px; align-items: start; }
    #readyCheck li b { display: block; }
    #readyCheck li span.m { opacity: .85; font-size: 12px; }
    #readyCheck .dot, #recHealth { width: 12px; height: 12px; border-radius: 50%; background: #666; margin-top: 3px; display: inline-block; }
    #readyCheck .dot.ok, #recHealth.green { background: #3ecf6e; box-shadow: 0 0 6px #3ecf6e88; }
    #readyCheck .dot.warn, #recHealth.amber { background: #f5b83d; box-shadow: 0 0 6px #f5b83d88; }
    #readyCheck .dot.bad, #recHealth.red { background: #ff5a4a; box-shadow: 0 0 8px #ff5a4aaa; }
    #readyCheck .dot.info { background: #7a8494; }
    #readyCheck footer { display: flex; gap: 8px; align-items: center; padding: 10px 14px; border-top: 1px solid var(--k-line-strong, #333); }
    #readyCheck footer .sum { margin-right: auto; font-weight: 600; }
    #readyCheck footer button { border: 1px solid var(--k-line-strong, #3a3d44); background: var(--k-surface, #1f2228); color: inherit; border-radius: 8px; padding: 6px 12px; cursor: pointer; font: inherit; }
    #readyCheck footer button.go { background: #e5484d; border-color: transparent; color: #fff; font-weight: 650; }
    #recHealth { margin: 0 8px 0 4px; vertical-align: middle; cursor: help; }
    #recHealth[hidden] { display: none; }`;
    document.head.appendChild(st);
  }
  const ROWS = [["framing", "Framing"], ["focus", "Focus"], ["light", "Light"], ["mic", "Mic"]];
  function build() {
    if (R.el) return R.el;
    css();
    const el = document.createElement("div");
    el.id = "readyCheck"; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Ready to record?"); el.hidden = true;
    el.dataset.feature = "record.ready_check";
    el.innerHTML = `<header>🎬 Ready to record?<button type="button" class="x" data-close aria-label="Close">×</button></header>
      <div class="rc-body"><div><video id="rcVideo" muted playsinline autoplay></video><div class="rc-nocam" id="rcNoCam" hidden>No camera — voice only.<br>Framing, focus and light are skipped.</div></div>
      <ul>${ROWS.map(([k, n]) => `<li data-row="${k}"><i class="dot info"></i><div><b>${n}</b><span class="m">Checking…</span></div></li>`).join("")}</ul></div>
      <footer><span class="sum" id="rcSum">Checking…</span><button type="button" id="rcClose">Close</button><button type="button" class="go" id="rcGo" title="Start the take (the countdown as usual)">● Record now</button></footer>`;
    document.body.appendChild(el);
    el.querySelector("[data-close]").onclick = close; $("rcClose").onclick = close;
    $("rcGo").onclick = () => { close(); S().readyGo = true; if (S().record) S().record(); };
    R.el = el;
    return el;
  }
  function paint(rows) {
    R.rows = rows;
    for (const [k] of ROWS) {
      const li = R.el.querySelector(`[data-row="${k}"]`), r = rows[k] || { state: "info", msg: "—" };
      li.querySelector(".dot").className = "dot " + r.state; li.querySelector(".m").textContent = r.msg; li.dataset.state = r.state;
    }
    const c = combine(rows);
    R.el.dataset.state = c.state;
    $("rcSum").textContent = c.state === "ok" ? "✓ Ready — looks and sounds good" : c.state === "warn" ? "Almost — fix the amber line(s) for a better take" : "Fix the red line first";
  }
  function tick() {
    if (!R.el || R.el.hidden) return;
    const now = performance.now();
    micSample(R.mic, now);
    const m = S().meter || {};
    const rows = { mic: analyzeMic(R.mic, Math.max(0, (m.clips || 0) - R.clips0)) };
    const d = R.video && R.video.srcObject ? readFrame(R, R.video) : null;
    if (d) Object.assign(rows, analyzeFrame(d, FW, FH));
    else if (!R.video || !R.video.srcObject) { const skip = { state: "info", msg: "No camera (voice only) — skipped." }; Object.assign(rows, { framing: skip, focus: skip, light: skip }); }
    else Object.assign(rows, { framing: { state: "info", msg: "Waiting for the camera…" }, focus: { state: "info", msg: "Waiting for the camera…" }, light: { state: "info", msg: "Waiting for the camera…" } });
    paint(rows);
  }
  async function open() {
    build().hidden = false;
    R.mic = []; R.clips0 = (S().meter && S().meter.clips) || 0;
    // the mic: the Studio's own meter (the same processing as a take); started for the check if it is not running
    if (S().meterRunning && !S().meterRunning() && S().startTestMic) { try { await S().startTestMic(); R.ownMeter = true; } catch (_) { R.ownMeter = false; } }
    const cam = await cameraForCheck();
    R.video = $("rcVideo");
    R.video.srcObject = cam || null; R.video.hidden = !cam; $("rcNoCam").hidden = !!cam;
    if (cam) R.video.play().catch(() => {});
    clearInterval(R.timer); R.timer = setInterval(tick, 400); tick();
  }
  function close() {
    if (!R.el) return;
    R.el.hidden = true; clearInterval(R.timer); R.timer = 0;
    if (R.video) R.video.srcObject = null;
    if (R.ownCam) { R.ownCam.getTracks().forEach((t) => t.stop()); R.ownCam = null; }
    if (R.ownMeter && S().stopTestMic) { try { S().stopTestMic(); } catch (_) {} }
    R.ownMeter = false;
  }
  const toggle = () => (R.el && !R.el.hidden ? close() : open());

  // ------------------------------------------------------------------ live health light while recording
  function healthEl() {
    let el = $("recHealth");
    if (!el) {
      css();
      el = document.createElement("span"); el.id = "recHealth"; el.hidden = true; el.setAttribute("role", "status"); el.dataset.feature = "record.health_light";
      const meter = $("meter");
      if (meter && meter.parentNode) meter.parentNode.insertBefore(el, meter); else document.body.appendChild(el);
    }
    return el;
  }
  function healthTick() {
    const H = R.health, el = healthEl(), recOn = !!(S().isRecording && S().isRecording());
    if (!recOn) { if (!el.hidden) { el.hidden = true; H.mic = []; H.freeze = null; H.silentSince = 0; } return; }
    if (el.hidden) { el.hidden = false; H.mic = []; H.clips0 = (S().meter && S().meter.clips) || 0; H.freeze = new FreezeWatch(); H.silentSince = 0; }
    const now = performance.now(), issues = [];
    let state = "ok";
    const add = (st, msg) => { state = worst(state, st); issues.push(msg); };
    // mic: clipping in the last 2 s, silence for 8 s, nothing at all
    const m = S().meter || {};
    if (m.clipAt && now - m.clipAt < 2000) add("bad", "Mic clipping — lower the gain");
    if (m.voiceDb != null && now - (m.last || 0) < 1000) {
      if (m.voiceDb < -55) { if (!H.silentSince) H.silentSince = now; } else H.silentSince = 0;
      if (H.silentSince && now - H.silentSince > 8000) add("warn", "No voice for a while — is the mic muted?");
    } else add("bad", "No signal from the microphone");
    // camera: unplugged / frozen / too dark / you out of the frame
    const cam = takeCamera();
    if (camWanted()) {
      const tr = cam && cam.getVideoTracks()[0];
      if (!tr || tr.readyState !== "live") add("bad", "Camera lost — check the cable");
      else {
        if (!H.video || H.video.srcObject !== cam) { H.video = H.video || document.createElement("video"); H.video.muted = true; H.video.playsInline = true; H.video.srcObject = cam; H.video.play().catch(() => {}); }
        const d = readFrame(H, H.video);
        if (d) {
          if (H.freeze.update(d, now)) add("bad", "Camera picture frozen");
          const a = analyzeFrame(d, FW, FH);
          if (a.light.state === "bad") add("warn", "Picture too dark");
          if (!a.face) add("warn", "You are out of the frame");
          else if (a.framing.state === "bad") add("warn", "Head cut off at the top");
        }
      }
    }
    const light = state === "bad" ? "red" : state === "warn" ? "amber" : "green";
    el.className = light; el.dataset.state = state;
    el.title = "Recording health: " + (issues.length ? issues.join(" · ") : "all good — the mic and the camera look fine");
    H.last = { state, light, issues };
  }
  function boot() { clearInterval(R.health.timer); R.health.timer = setInterval(healthTick, 1000); }
  root.addEventListener("keydown", (ev) => {
    if (!ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.code === "KeyR" || (!ev.code && /^r$/i.test(ev.key))) { ev.preventDefault(); toggle(); }
  }, true);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
  root.KhReadyCheck = Object.assign({}, API, { open, close, toggle, isOpen: () => !!(R.el && !R.el.hidden), healthTick, health: () => R.health.last, rows: () => R.rows, _R: R });
})(typeof window !== "undefined" ? window : globalThis);
