/* Natural look — three small helpers for a calm, natural picture and sound (khordegir/natural_look.py).

   1. Framing guide (View → Framing guide on camera previews, Alt+G; off by default): thirds, an eye line and a
      headroom band drawn OVER the camera previews (the picture-in-picture preview, Ready to record?, Test camera).
      It is a page overlay next to the <video>, never inside the stage and hidden while recording, so it is never in
      the video.
   2. Camera lock (Record → Lock exposure & white balance; Record → Anti-flicker 50 Hz / 60 Hz): once the camera has
      settled, exposure and white balance are switched to manual at their current values so the picture stops
      "breathing" when you move or the light changes. With anti-flicker the locked exposure time is a whole number of
      mains half-cycles (10 ms steps at 50 Hz, 8.3 ms at 60 Hz) so lamps do not band or flicker, and on Linux the
      server also sets the webcam's own power-line filter (v4l2 power_line_frequency).
   3. Gentle room / echo reduction on export audio (Export → Gentle room & echo reduction on finished videos): the
      toggle here; the filter itself runs at Finish → MP4 (natural_look.py).

   Prefs: framingGuide · camLock · antiFlicker ("off" | "50" | "60") · roomClean · roomCleanAmount ("gentle" | "more").
   Browser: window.KhNaturalLook · Node: module.exports (the pure helpers). */
(function (root) {
  "use strict";
  const DEFAULTS = { framingGuide: false, camLock: false, antiFlicker: "off", roomClean: false, roomCleanAmount: "gentle" };
  const TARGETS = ["#camPreview", "#rcVideo", "#cpTestVideo"];

  // where the picture sits inside its element (object-fit contain / cover / fill)
  function contentRect(bw, bh, vw, vh, fit) {
    if (!vw || !vh || fit === "fill") return { x: 0, y: 0, w: bw, h: bh, clip: false };
    const s = fit === "cover" ? Math.max(bw / vw, bh / vh) : Math.min(bw / vw, bh / vh);
    const w = vw * s, h = vh * s;
    return { x: (bw - w) / 2, y: (bh - h) / 2, w, h, clip: fit === "cover" };
  }
  // the guide in picture fractions: thirds, the eye line (a little above the upper third), the headroom band
  function guide() {
    return { thirdsX: [1 / 3, 2 / 3], thirdsY: [1 / 3, 2 / 3], eye: 0.36, headTop: [0.05, 0.12], center: 0.5 };
  }
  // a flicker-free exposure time (Chrome's unit: 100 µs) near ``t``: a whole number of mains half-cycles
  function flickerExposure(t, hz, min, max) {
    const step = hz === 50 || hz === "50" ? 100 : hz === 60 || hz === "60" ? 1000 / 12 : 0;
    let v = +t || 0;
    if (step) v = Math.max(1, Math.round(v / step)) * step;
    if (isFinite(+min) && v < +min) v = step ? Math.ceil(+min / step) * step : +min;
    if (isFinite(+max) && v > +max) v = step ? Math.max(step, Math.floor(+max / step) * step) : +max;
    if (isFinite(+max) && v > +max) v = +max;
    return Math.round(v * 100) / 100;
  }
  // the applyConstraints advanced set for a track: lock (manual at the current values) or back to automatic
  function lockConstraints(caps, settings, lock, hz) {
    caps = caps || {}; settings = settings || {};
    const adv = {}, has = (k, v) => Array.isArray(caps[k]) && caps[k].includes(v);
    if (lock) {
      if (has("exposureMode", "manual")) {
        adv.exposureMode = "manual";
        if (caps.exposureTime && settings.exposureTime) {
          adv.exposureTime = flickerExposure(settings.exposureTime, hz, caps.exposureTime.min, caps.exposureTime.max);
        }
      }
      if (has("whiteBalanceMode", "manual")) {
        adv.whiteBalanceMode = "manual";
        if (caps.colorTemperature && settings.colorTemperature) adv.colorTemperature = settings.colorTemperature;
      }
    } else {
      if (has("exposureMode", "continuous")) adv.exposureMode = "continuous";
      if (has("whiteBalanceMode", "continuous")) adv.whiteBalanceMode = "continuous";
    }
    return adv;
  }
  const API = { DEFAULTS, TARGETS, contentRect, guide, flickerExposure, lockConstraints };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }

  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const prefs = () => Object.assign({}, DEFAULTS, S().prefs ? S().prefs() : {});
  const setPref = (patch) => { if (S().prefs) { Object.assign(S().prefs(), patch); if (S().savePrefs) S().savePrefs(); } show(); };
  const status = (t, bad) => { if (S().setStatus) S().setStatus(t, bad); };
  const recording = () => !!S().rec || document.body.classList.contains("recording");

  // ---------------------------------------------------------------- 1. framing guide
  const SVGNS = "http://www.w3.org/2000/svg";
  function overlayFor(v) {
    let o = v.nextElementSibling && v.nextElementSibling.classList && v.nextElementSibling.classList.contains("fg-overlay") ? v.nextElementSibling : null;
    if (o) return o;
    o = document.createElement("div"); o.className = "fg-overlay"; o.dataset.for = v.id || "";
    o.setAttribute("aria-hidden", "true");
    o.style.cssText = "position:absolute;pointer-events:none;z-index:3;overflow:hidden";
    const g = guide(), svg = document.createElementNS(SVGNS, "svg");
    svg.setAttribute("viewBox", "0 0 100 100"); svg.setAttribute("preserveAspectRatio", "none");
    svg.style.cssText = "position:absolute;inset:0;width:100%;height:100%";
    const line = (x1, y1, x2, y2, cls, dash) => { const l = document.createElementNS(SVGNS, "line"); Object.entries({ x1, y1, x2, y2 }).forEach(([k, val]) => l.setAttribute(k, val));
      l.setAttribute("class", cls); l.setAttribute("stroke", cls === "fg-eye" ? "rgba(120,220,255,.85)" : "rgba(255,255,255,.55)"); l.setAttribute("stroke-width", cls === "fg-eye" ? "1.6" : "1");
      l.setAttribute("vector-effect", "non-scaling-stroke"); if (dash) l.setAttribute("stroke-dasharray", "4 4"); svg.appendChild(l); };
    g.thirdsX.forEach((x) => line(x * 100, 0, x * 100, 100, "fg-third"));
    g.thirdsY.forEach((y) => line(0, y * 100, 100, y * 100, "fg-third"));
    line(0, g.eye * 100, 100, g.eye * 100, "fg-eye", true);
    const band = document.createElementNS(SVGNS, "rect");
    band.setAttribute("class", "fg-head"); band.setAttribute("x", "0"); band.setAttribute("width", "100");
    band.setAttribute("y", String(g.headTop[0] * 100)); band.setAttribute("height", String((g.headTop[1] - g.headTop[0]) * 100));
    band.setAttribute("fill", "rgba(255,210,90,.14)"); band.setAttribute("stroke", "rgba(255,210,90,.6)"); band.setAttribute("vector-effect", "non-scaling-stroke");
    svg.appendChild(band);
    const c = document.createElementNS(SVGNS, "circle");
    c.setAttribute("cx", "50"); c.setAttribute("cy", String(g.eye * 100)); c.setAttribute("r", "0.8"); c.setAttribute("fill", "rgba(120,220,255,.9)");
    svg.appendChild(c);
    const lab = document.createElement("div");
    lab.textContent = "top of head ↕ · eyes on the blue line";
    lab.style.cssText = "position:absolute;right:6px;top:2px;font:11px/1.3 system-ui,sans-serif;color:rgba(255,230,160,.9);text-shadow:0 1px 2px #000";
    o.appendChild(svg); o.appendChild(lab);
    v.insertAdjacentElement("afterend", o);
    return o;
  }
  function place(v, o) {
    const cs = getComputedStyle(v);
    const visible = !v.hidden && cs.display !== "none" && cs.visibility !== "hidden" && v.offsetWidth > 20 && v.offsetHeight > 20;
    if (!visible || !prefs().framingGuide || recording()) { o.hidden = true; return; }
    const r = contentRect(v.clientWidth, v.clientHeight, v.videoWidth || 16, v.videoHeight || 9, cs.objectFit || "contain");
    // the visible part of the picture (cover crops it): the guide follows the picture, cut to the element
    const bx = v.offsetLeft + v.clientLeft, by = v.offsetTop + v.clientTop;
    const vx = Math.max(0, r.x), vy = Math.max(0, r.y), vw = Math.min(v.clientWidth, r.w + Math.min(0, r.x) * 2), vh = Math.min(v.clientHeight, r.h + Math.min(0, r.y) * 2);
    Object.assign(o.style, { left: bx + vx + "px", top: by + vy + "px", width: vw + "px", height: vh + "px" });
    const svg = o.querySelector("svg");
    // with cover the picture is larger than the element: map picture fractions to the visible window
    const sx = r.w / vw, sy = r.h / vh, ox = (-Math.min(0, r.x)) / r.w * 100, oy = (-Math.min(0, r.y)) / r.h * 100;
    svg.setAttribute("viewBox", `${ox.toFixed(2)} ${oy.toFixed(2)} ${(100 / sx).toFixed(2)} ${(100 / sy).toFixed(2)}`);
    o.hidden = false;
  }
  function tick() {
    TARGETS.forEach((sel) => {
      const v = document.querySelector(sel);
      if (!v) return;
      const o = v.nextElementSibling && v.nextElementSibling.classList && v.nextElementSibling.classList.contains("fg-overlay") ? v.nextElementSibling : (prefs().framingGuide ? overlayFor(v) : null);
      if (o) place(v, o);
    });
  }

  // ---------------------------------------------------------------- 2. camera lock + anti-flicker
  const tracks = new Set();
  const live = () => [...tracks].filter((t) => t.readyState === "live");
  async function applyTo(t, lock, hz) {
    if (!t.getCapabilities || !t.applyConstraints) return "this camera does not report its controls";
    const adv = lockConstraints(t.getCapabilities(), t.getSettings ? t.getSettings() : {}, lock, hz === "off" ? 0 : hz);
    if (!Object.keys(adv).length) return lock ? "this camera / browser cannot lock exposure — set it in the camera's own app" : "";
    try { await t.applyConstraints({ advanced: [adv] }); return ""; } catch (e) { return e.message || String(e); }
  }
  async function applyAll(why) {
    const p = prefs(), out = [];
    for (const t of live()) { const m = await applyTo(t, !!p.camLock, p.antiFlicker); if (m) out.push(m); }
    if (why) status(why + (out.length ? " — " + out[0] : ""), !!out.length);
    return out;
  }
  async function antiFlickerServer(hz) {
    try {
      const r = await (await fetch("/live/camera/antiflicker", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ hz }) })).json();
      return r;
    } catch (e) { return { ok: false, error: e.message }; }
  }
  function watch(stream) {
    if (!stream || !stream.getVideoTracks) return stream;
    stream.getVideoTracks().forEach((t) => {
      if (tracks.has(t)) return;
      tracks.add(t);
      t.addEventListener("ended", () => tracks.delete(t));
      const p = prefs();
      // let the camera settle on its automatic exposure first, then lock at those values
      if (p.camLock || p.antiFlicker !== "off") setTimeout(() => { if (t.readyState === "live") applyTo(t, !!prefs().camLock, prefs().antiFlicker); }, 1500);
    });
    return stream;
  }
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia && !navigator.mediaDevices.__khNatural) {
    const orig = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = (c) => orig(c).then(watch);
    navigator.mediaDevices.__khNatural = true;
  }

  // ---------------------------------------------------------------- menus
  function show() {
    const p = prefs();
    if ($("mFramingGuide")) $("mFramingGuide").checked = !!p.framingGuide;
    if ($("mCamLock")) $("mCamLock").checked = !!p.camLock;
    if ($("mAntiFlicker")) $("mAntiFlicker").value = String(p.antiFlicker || "off");
    if ($("mRoomClean")) $("mRoomClean").checked = !!p.roomClean;
    if ($("exRoomClean")) $("exRoomClean").checked = !!p.roomClean;
    if ($("exRoomCleanAmount")) $("exRoomCleanAmount").value = p.roomCleanAmount || "gentle";
    tick();
  }
  function toggleGuide() { setPref({ framingGuide: !prefs().framingGuide }); status("Framing guide " + (prefs().framingGuide ? "on — on the camera previews only, never in the video" : "off")); }
  function wire() {
    if ($("mFramingGuide")) $("mFramingGuide").onchange = () => { setPref({ framingGuide: $("mFramingGuide").checked }); };
    if ($("mCamLock")) $("mCamLock").onchange = () => { setPref({ camLock: $("mCamLock").checked }); applyAll($("mCamLock").checked ? "Exposure & white balance locked" : "Camera back on automatic"); };
    if ($("mAntiFlicker")) $("mAntiFlicker").onchange = async () => {
      const hz = $("mAntiFlicker").value; setPref({ antiFlicker: hz });
      await applyAll();
      const r = hz === "off" ? null : await antiFlickerServer(hz);
      status(hz === "off" ? "Anti-flicker off" : "Anti-flicker " + hz + " Hz" + (r && r.devices && r.devices.length ? " · webcam filter set (" + r.devices.join(", ") + ")" : r && r.note ? " · " + r.note : ""));
    };
    const room = (on) => { setPref({ roomClean: on }); status("Gentle room & echo reduction " + (on ? "on for finished videos" : "off")); };
    if ($("mRoomClean")) $("mRoomClean").onchange = () => room($("mRoomClean").checked);
    if ($("exRoomClean")) $("exRoomClean").onchange = () => room($("exRoomClean").checked);
    if ($("exRoomCleanAmount")) $("exRoomCleanAmount").onchange = () => setPref({ roomCleanAmount: $("exRoomCleanAmount").value === "more" ? "more" : "gentle" });
    document.addEventListener("keydown", (ev) => {
      if (!ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
      if (ev.code === "KeyG" || (!ev.code && /^g$/i.test(ev.key))) { ev.preventDefault(); toggleGuide(); }
    });
    addEventListener("resize", tick);
    setInterval(tick, 300);
    show();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire); else setTimeout(wire, 0);
  root.KhNaturalLook = Object.assign({}, API, { show, tick, toggleGuide, applyAll, watch, tracks: () => live() });
})(typeof window !== "undefined" ? window : globalThis);
