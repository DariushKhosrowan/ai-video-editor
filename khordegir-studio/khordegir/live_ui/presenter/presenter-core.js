/* Presenter Studio — shared rules for the live engine: looks, layouts, video.yaml keys, framing, calm reframing.
   Mirror of khordegir/presenter_studio.py (tests/test_presenter_live.py checks both give the same answers).
   Browser: window.PresenterCore · Node: module.exports. */
(function (root) {
  "use strict";
  const W = 1920, H = 1080;
  const TRANSITION_S = { normal: 0.6, calm: 1.6 };
  const LAYOUT_WORDS = {
    off: "off", hidden: "off", hide: "off", none: "off", no: "off", false: "off", voice: "off", "voice-only": "off",
    corner: "corner", pip: "corner", bubble: "corner", "picture-in-picture": "corner", "corner-bubble": "corner",
    side: "side", "side-presenter": "side", split: "side",
    full: "full", front: "full", "in-front": "full", fullscreen: "full", "full-screen": "full", presenter: "full",
  };
  const ALIASES = { "dark-studio-warm-lamp": "dark-studio-warm", "warm-lamp": "dark-studio-warm", "dark-warm": "dark-studio-warm", "warm-studio": "dark-studio-warm",
    "dark-cool": "dark-studio-cool", "cool-studio": "dark-studio-cool", "studio-dark": "dark-studio", "dark-room": "dark-studio", darkstudio: "dark-studio", dark: "black", noir: "black", grey: "neutral", gray: "neutral", paper: "neutral", charcoal: "neutral", backdrop: "neutral", study: "calm-study", candle: "calm-study", scriptorium: "calm-study", library: "library-window",
    window: "library-window", studio: "modern-studio", modern: "modern-studio", "in-front-of-the-slide": "slide",
    stage: "slide", "slide-behind": "slide", bubble: "corner-bubble", corner: "corner-bubble",
    "blur-background": "blur-room", "background-blur": "blur-room", meet: "blur-room", "real-room": "blur-room", "my-room": "blur-room",
    "dim-blur": "dim-room", "dim-and-blur": "dim-room", dim: "dim-room", "background-dimmer": "dim-room", dimmer: "dim-room" };
  const CORNER_POS = ["tl", "tr", "bl", "br"], FULL_POS = ["left", "right", "center"];
  let DOC = null;

  const slug = (v) => String(v == null ? "" : v).trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  const clone = (o) => JSON.parse(JSON.stringify(o));
  function merge(a, b) {
    const out = clone(a || {});
    Object.keys(b || {}).forEach((k) => {
      const v = b[k];
      out[k] = v && typeof v === "object" && !Array.isArray(v) && out[k] && typeof out[k] === "object" && !Array.isArray(out[k]) ? merge(out[k], v) : clone(v);
    });
    return out;
  }
  function setPresets(doc) { DOC = doc; return DOC; }
  async function loadPresets(url) {
    const r = await fetch(url || "/assets/presenter/presets.json", { cache: "no-store" });
    return setPresets(await r.json());
  }
  function findPreset(v) {
    if (!DOC) return null;
    let k = slug(v); if (!k) return null;
    k = ALIASES[k] || k;
    const p = DOC.presets.find((x) => x.id === k || slug(x.name) === k);
    return p ? clone(p) : null;
  }
  function resolveLook(look) {
    const p = findPreset(look) || findPreset(DOC.channelDefaults.default);
    return merge(DOC.defaults, p);
  }
  function normalizeLayout(v) {
    if (v === undefined || v === null || v === "") return null;
    if (typeof v === "boolean") return v ? null : "off";
    if (typeof v === "object") return normalizeLayout(v.layout || v.mode);
    return LAYOUT_WORDS[slug(v)] || LAYOUT_WORDS[String(v).trim().toLowerCase()] || null;
  }
  function parseBg(v) {
    if (v === undefined || v === null || v === "") return null;
    const s = String(v).trim(), low = s.toLowerCase();
    if (low === "stage" || low === "slide") return { kind: "stage" };
    if (["stage-blur", "blur", "slide-blur", "blurred-stage", "stage_blur"].includes(low)) return { kind: "stage-blur" };
    if (["none", "off", "transparent"].includes(low)) return { kind: "none" };
    const ds = slug(s);
    // his real room behind him (person-model matte): blurred, or blurred + dimmed + desaturated
    if (["room-blur", "room", "blur-room", "blur-background", "background-blur", "real-room", "my-room"].includes(ds)) return { kind: "room", ref: "blur" };
    if (["room-dim", "dim-room", "dim-blur", "dim-and-blur", "background-dimmer", "dimmer"].includes(ds)) return { kind: "room", ref: "dim" };
    if (["natural-room", "keep-room", "camera-room", "room-natural"].includes(ds)) return { kind: "room", ref: "dim" };
    if (["dark-studio", "studio-dark", "dark-room", "darkstudio"].includes(ds)) return { kind: "set", ref: "dark-studio" };
    if (["dark-studio-warm", "dark-studio-warm-lamp", "warm-lamp", "dark-warm", "warm-studio"].includes(ds)) return { kind: "set", ref: "dark-studio-warm" };
    if (["dark-studio-cool", "dark-cool", "cool-studio"].includes(ds)) return { kind: "set", ref: "dark-studio-cool" };
    if (["black", "neutral", "grey", "gray", "charcoal", "paper", "backdrop"].includes(low)) return { kind: "set", ref: low === "black" ? "black" : "neutral" };
    if (/^#[0-9a-f]{3}([0-9a-f]{3})?$/i.test(s)) return { kind: "color", ref: s };
    const m = s.match(/^(set|image|video|color|img|clip|loop|room)\s*:\s*(.+)$/i);
    if (m && m[1].toLowerCase() === "room") return { kind: "room", ref: /^dim/i.test(m[2].trim()) ? "dim" : "blur" };
    if (m) { const kind = ({ img: "image", clip: "video", loop: "video" })[m[1].toLowerCase()] || m[1].toLowerCase(); return { kind, ref: m[2].trim() }; }
    if (["calm-study", "library-window", "modern-studio", "black", "neutral", "dark-studio", "dark-studio-warm", "dark-studio-cool"].includes(slug(s))) return { kind: "set", ref: slug(s) };
    if (/\.(mp4|webm|mov|mkv)$/i.test(low)) return { kind: "video", ref: s };
    if (/\.(png|jpe?g|webp|avif)$/i.test(low)) return { kind: "image", ref: s };
    return null;
  }
  function normalizePos(v, layout) {
    if (v === undefined || v === null || v === "") return null;
    let k = slug(v);
    k = ({ "top-left": "tl", "top-right": "tr", "bottom-left": "bl", "bottom-right": "br", l: "left", r: "right", middle: "center", centre: "center", c: "center" })[k] || k;
    if (layout === "corner") return CORNER_POS.includes(k) ? k : (({ left: "bl", right: "br" })[k] || null);
    if (FULL_POS.includes(k)) return k;
    return ({ tl: "left", bl: "left", tr: "right", br: "right" })[k] || null;
  }
  // the presenter keys a beat sets explicitly (slide payload: presenter_layout / presenter_look / presenter_bg / ...)
  function beatSpec(raw) {
    const out = {};
    if (!raw || typeof raw !== "object") return out;
    let lay = normalizeLayout(raw.presenter);
    if (raw.presenter_layout != null) lay = normalizeLayout(raw.presenter_layout) || lay;
    const look = raw.presenter_look ? findPreset(raw.presenter_look) : null;
    if (look) out.look = look.id;
    if (lay) out.layout = lay;
    const bg = parseBg(raw.presenter_bg);
    if (bg) out.bg = bg.kind + (bg.ref ? ":" + bg.ref : "");
    if (bg && bg.kind === "color") out.bg = bg.ref;
    const pos = normalizePos(raw.presenter_pos, lay || (look && look.layout) || "full");
    if (pos) out.pos = pos;
    if (raw.presenter_size != null && raw.presenter_size !== "" && isFinite(+raw.presenter_size)) out.size = Math.max(0.14, Math.min(0.40, +raw.presenter_size));
    return out;
  }
  function applySpec(state, spec) {
    const st = Object.assign({}, state);
    if (spec.look) {
      const p = findPreset(spec.look) || {};
      Object.assign(st, { look: p.id || spec.look, layout: p.layout || st.layout || "corner", bg: p.bg || "none", pos: p.pos || null, size: p.size || st.size || 0.24 });
    }
    ["layout", "bg", "pos", "size"].forEach((k) => { if (spec[k] !== undefined && spec[k] !== null) st[k] = spec[k]; });
    // going full screen from a look with no backdrop of its own (the corner bubble): the Neutral backdrop by default
    if (st.layout === "full" && !spec.bg && (!st.bg || st.bg === "none")) st.bg = DOC && DOC.channelDefaults.fullBg ? DOC.channelDefaults.fullBg : "set:" + ((DOC && DOC.channelDefaults.full) || "dark-studio");
    if (st.layout === "corner" && !CORNER_POS.includes(st.pos)) st.pos = "br";
    if ((st.layout === "full" || st.layout === "side") && !FULL_POS.includes(st.pos)) st.pos = "right";
    return st;
  }
  function defaultLook(data) {
    data = data || {};
    if (data.presenter_look && findPreset(data.presenter_look)) return findPreset(data.presenter_look).id;
    return DOC.channelDefaults[String(data.edit_style || "").trim().toLowerCase() === "calm" ? "calm" : "default"];
  }
  function initialState(data) {
    let st = applySpec({ layout: "corner", size: 0.24 }, { look: defaultLook(data) });
    const sp = beatSpec(data || {}); delete sp.look;
    return applySpec(st, sp);
  }
  const CAPTURE_WORDS = { "white-wall": "white-wall", wall: "white-wall", white: "white-wall", whitewall: "white-wall", "dark-room": "dark-room", dark: "dark-room",
    lamp: "dark-room", "dark-room-lamp": "dark-room", "dark-room-and-lamp": "dark-room", "no-wall": "dark-room", darkroom: "dark-room", auto: "auto", "auto-detect": "auto", detect: "auto", automatic: "auto" };
  function captureMode(v, dflt) { const k = slug(v && typeof v === "object" ? v.presenter_capture : v); return CAPTURE_WORDS[k] || (dflt == null ? "" : dflt); }
  const transitionSeconds = (calm) => TRANSITION_S[calm ? "calm" : "normal"];

  // ---------------------------------------------------------------- framing (same maths as presenter_studio.py)
  function cornerBox(pos, size) {
    const w = W * size, h = w, m = 36;
    return [pos === "tr" || pos === "br" ? W - w - m : m, pos === "bl" || pos === "br" ? H - h : m, w, h];
  }
  function sidePanel(pos, frac) { frac = frac || 0.38; const pw = W * frac; return [pos !== "left" ? W - pw : 0, 0, pw, H]; }
  function stageRect(layout, pos, frac) {
    frac = frac || 0.38;
    if (layout !== "side") return [0, 0, W, H];
    const sw = W * (1 - frac) - 48, sh = sw * 9 / 16;
    return [pos !== "left" ? 24 : W * frac + 24, (H - sh) / 2, sw, sh];
  }
  function frameTarget(bbox, camW, camH, state, look) {
    look = look || resolveLook(state.look);
    const fr = look.framing || {}, headroom = fr.headroom != null ? +fr.headroom : 0.09;
    let [x0, y0, x1, y1] = bbox.map(Number);
    [x0, x1] = [Math.max(0, Math.min(x0, x1)), Math.min(1, Math.max(x0, x1))];
    [y0, y1] = [Math.max(0, Math.min(y0, y1)), Math.min(1, Math.max(y0, y1))];
    // nobody (or only a speck of matte noise: a lamp, a corner of the room) → the camera centred as it is. A tiny box
    // used to be framed like a person: scaled ×2.4 around the speck, which pushed the real person off the frame
    if (!plausiblePerson([x0, y0, x1, y1])) [x0, y0, x1, y1] = [0.3, 0.15, 0.7, 1.0];
    const aspect = camW / (camH || 1), layout = state.layout || "full", pos = state.pos || "right";
    const k = +(look.scale || 1), cut = y1 > 0.97;
    if (layout === "corner") {
      const [bx, by, bw, bh] = cornerBox(CORNER_POS.includes(pos) ? pos : "br", +(state.size || look.size || 0.24));
      const visH = Math.min(y1, y0 + (x1 - x0) * 1.15) - y0;
      const ch = bh * 0.94 / Math.max(0.08, visH), cw = ch * aspect, cx = (x0 + x1) / 2;
      return { x: bx + bw / 2 - cx * cw, y: by + bh * 0.06 - y0 * ch, w: cw, h: ch };
    }
    let tx;
    if (layout === "side") { const [px, , pw] = sidePanel(pos); tx = px + pw / 2; }
    else tx = ({ left: W / 3, right: W * 2 / 3, center: W / 2 })[pos] || W * 2 / 3;
    let ch = cut ? (H * (1 - headroom)) / Math.max(0.15, 1 - y0) * k : (H * 0.85) / Math.max(0.15, y1 - y0) * k;
    ch = Math.max(H * 0.8, Math.min(H * 2.4, ch));
    let cw = ch * aspect; const cx = (x0 + x1) / 2;
    let x = tx - cx * cw, y = cut ? H * headroom - y0 * ch : H * 0.97 - y1 * ch;
    const eyeLine = fr.eyeLine;
    if (cut && eyeLine) {   // eyes on the upper third (half a head below the head top; a head ≈ 0.45 × the shoulder width)
      const eye = y0 + 0.5 * 0.45 * (x1 - x0) * aspect;
      y = H * eyeLine - eye * ch;
      y = Math.min(H * 0.14 - y0 * ch, Math.max(H * 0.04 - y0 * ch, y));
    }
    const [px, , pw] = layout === "side" ? sidePanel(pos) : [0, 0, W, H];
    if (look.cover || (parseBg(state.bg) || {}).kind === "room") {   // his own room: the picture always covers the frame
      if (ch < H || cw < pw) {
        const k = Math.max(H / ch, pw / cw);
        ch *= k; cw *= k;
        x = tx - cx * cw;
        y = cut ? H * (eyeLine || 0.33) - (y0 + 0.5 * 0.45 * (x1 - x0) * aspect) * ch : y * k;
      }
      x = Math.min(px, Math.max(px + pw - cw, x));
      y = Math.min(0, Math.max(H - ch, y));
    }
    return { x, y, w: cw, h: ch };
  }
  // a matte box that can be a person: at least 15 % of the camera's height and 5 % of its width (a speck of matte noise
  // is not one). Same rule as presenter_studio.plausible_person.
  const MIN_PERSON_H = 0.15, MIN_PERSON_W = 0.05;
  function plausiblePerson(bbox) {
    if (!bbox || bbox.length !== 4 || !bbox.every((v) => isFinite(+v))) return false;
    const [x0, y0, x1, y1] = bbox.map(Number);
    return Math.abs(y1 - y0) >= MIN_PERSON_H && Math.abs(x1 - x0) >= MIN_PERSON_W;
  }
  // share of the output frame the camera picture covers (0..1): 0 = the presenter is entirely off screen
  function visibleFraction(rect) {
    if (!rect || !(rect.w > 0) || !(rect.h > 0)) return 0;
    const ix = Math.max(0, Math.min(W, rect.x + rect.w) - Math.max(0, rect.x));
    const iy = Math.max(0, Math.min(H, rect.y + rect.h) - Math.max(0, rect.y));
    return (ix * iy) / (W * H);
  }
  // getUserMedia / camera failures → one plain message the owner can act on (Camera test, the stage's error card)
  function cameraErrorInfo(err) {
    const name = String((err && (err.name || err.code)) || ""), msg = String((err && err.message) || err || "");
    const low = (name + " " + msg).toLowerCase();
    const out = classify();
    out.detail = (name ? name + ": " : "") + msg;   // the browser's own words, for a bug report
    return out;
    function classify() {
      if (/notallowed|permission|securityerror|denied/.test(low))
        return { code: "denied", title: "Camera permission denied", message: "The camera is blocked for this page. Allow it (browser: the camera icon in the address bar; Windows: Settings → Privacy & security → Camera → allow desktop apps; macOS: System Settings → Privacy & Security → Camera), then press Retry." };
      if (/notfound|devicesnotfound|no camera|requested device not found|overconstrained/.test(low))
        return { code: "no-device", title: "No camera found", message: "No camera is connected (or the one chosen before is gone). Plug a camera in, or pick another one in Test camera, then press Retry." };
      if (/notreadable|trackstart|could not start|in use|aborterror|busy/.test(low))
        return { code: "in-use", title: "Camera in use by another app", message: "The camera could not start — another app is using it (Zoom, Teams, OBS, the Camera app, another browser tab) or the system blocked it. Close that app, then press Retry." };
      if (/insecure|mediadevices|not supported|unsupported|undefined/.test(low))
        return { code: "unsupported", title: "Camera not available here", message: "This page cannot use a camera (it must be opened from the Studio on this computer — http://127.0.0.1 or localhost)." };
      if (/webgl/.test(low))
        return { code: "webgl", title: "Graphics (WebGL2) unavailable", message: "The cutout needs WebGL2. Turn on hardware acceleration in the browser, or update the graphics driver." };
      return { code: "unknown", title: "Camera error", message: (name ? name + ": " : "") + (msg || "the camera did not start") + " — press Retry, or open Test camera." };
    }
  }
  // ---------------------------------------------------------------- camera crop (natural camera and the cutout alike)
  // Crop = {preset: wide|medium|tight|custom, zoom 1…4, cx, cy (0…1, the crop's centre in the picture as you see it)}.
  // The crop has the window's aspect (full frame 16:9, the side panel, the square corner bubble); zoom 1 = the largest
  // such rectangle in the camera picture. Same maths as presenter_studio.crop_source / crop_placement.
  const CROP_PRESETS = { wide: { zoom: 1.0, cx: 0.5, cy: 0.5 }, medium: { zoom: 1.35, cx: 0.5, cy: 0.45 }, tight: { zoom: 1.9, cx: 0.5, cy: 0.4 } };
  const ZOOM_MIN = 1, ZOOM_MAX = 4;
  const clamp01 = (v, d) => (isFinite(+v) && v !== null && v !== "" ? Math.max(0, Math.min(1, +v)) : d);
  function normalizeCrop(c) {
    if (typeof c === "string") c = { preset: c };
    c = c && typeof c === "object" ? c : {};
    const pk = slug(c.preset), base = CROP_PRESETS[pk] || CROP_PRESETS.wide;
    const zoom = isFinite(+c.zoom) && c.zoom !== null && c.zoom !== "" ? Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, +c.zoom)) : base.zoom;
    return { preset: CROP_PRESETS[pk] ? pk : (c.zoom != null || c.cx != null || c.cy != null ? "custom" : "wide"), zoom, cx: clamp01(c.cx, base.cx), cy: clamp01(c.cy, base.cy) };
  }
  // the window the camera picture fills for a layout: [x, y, w, h] in the 1920×1080 frame
  function cameraWindow(state) {
    state = state || {};
    const lay = state.layout || "full", pos = state.pos;
    if (lay === "corner") {   // a camera window (not a cut-out person) floats off the bottom edge like the top one
      const p = CORNER_POS.includes(pos) ? pos : "br", b = cornerBox(p, +(state.size || 0.24));
      return p === "bl" || p === "br" ? [b[0], H - b[3] - 36, b[2], b[3]] : b;
    }
    if (lay === "side") return sidePanel(FULL_POS.includes(pos) ? pos : "right");
    return [0, 0, W, H];
  }
  // the crop's source rectangle in camera pixels {x, y, w, h} for a window of aspect winAspect
  function cropSource(crop, camW, camH, winAspect) {
    const c = normalizeCrop(crop);
    camW = +camW || 1280; camH = +camH || 720; winAspect = +winAspect || 16 / 9;
    let bw = camW, bh = camW / winAspect;
    if (bh > camH) { bh = camH; bw = camH * winAspect; }
    const w = bw / c.zoom, h = bh / c.zoom;
    const x = Math.max(0, Math.min(camW - w, c.cx * camW - w / 2)), y = Math.max(0, Math.min(camH - h, c.cy * camH - h / 2));
    return { x, y, w, h };
  }
  // where the WHOLE camera picture goes so the crop's source rectangle fills the window exactly (the rest is clipped
  // by the window, or by the frame): the live engines draw it there, the export places the full-resolution frame there
  function cropPlacement(crop, camW, camH, win) {
    win = win || [0, 0, W, H];
    camW = +camW || 1280; camH = +camH || 720;
    const s = cropSource(crop, camW, camH, win[2] / win[3]), k = win[2] / s.w;
    return { x: win[0] - s.x * k, y: win[1] - s.y * k, w: camW * k, h: camH * k };
  }
  // a placement zoomed by z about the window's centre (the Smart camera's punch-in, the stabilizer's margin), then
  // shifted by (dx, dy) output px, and kept covering the window (no camera edge ever shows). Same as
  // presenter_studio.zoom_placement
  function zoomPlacement(rect, win, z, dx, dy) {
    z = Math.max(1, +z || 1);
    const cx = win[0] + win[2] / 2, cy = win[1] + win[3] / 2;
    const ux = (cx - rect.x) / rect.w, uy = (cy - rect.y) / rect.h, w = rect.w * z, h = rect.h * z;
    let x = cx - ux * w + (+dx || 0), y = cy - uy * h + (+dy || 0);
    x = Math.min(win[0], Math.max(win[0] + win[2] - w, x)); y = Math.min(win[1], Math.max(win[1] + win[3] - h, y));
    return { x, y, w, h };
  }
  // the window's corner radius: the corner bubble is a soft rounded square, the side panel and full screen square
  const windowRadius = (state) => ((state && state.layout) === "corner" ? Math.round(cameraWindow(state)[2] * 0.14) : 0);
  // a point of the window (0…1) → the crop centre that puts it there (dragging the crop box on the preview)
  function cropCentreFromBox(box, camW, camH) {
    return { cx: clamp01((box.x + box.w / 2) / (+camW || 1), 0.5), cy: clamp01((box.y + box.h / 2) / (+camH || 1), 0.5) };
  }
  class Reframer {
    constructor(tau, deadzone) { this.tau = Math.max(0.05, +tau || 1.2); this.deadzone = deadzone == null ? 0.03 : +deadzone; this.cur = null; this.goal = null; this.vel = { x: 0, y: 0, w: 0, h: 0 }; }
    jump(t) { this.cur = Object.assign({}, t); this.goal = Object.assign({}, t); this.vel = { x: 0, y: 0, w: 0, h: 0 }; return Object.assign({}, t); }
    update(target, dt) {
      if (!this.cur) return this.jump(target);
      const g = this.goal || target;
      const far = Math.abs(target.x - g.x) > this.deadzone * W || Math.abs(target.y - g.y) > this.deadzone * H || Math.abs(target.h - g.h) > this.deadzone * 2 * g.h;
      if (far) this.goal = Object.assign({}, target);
      const omega = 2 / this.tau;
      for (const k of ["x", "y", "w", "h"]) {
        const x = this.cur[k], v = this.vel[k], xt = this.goal[k], e = Math.exp(-omega * dt), d = x - xt, tmp = (v + omega * d) * dt;
        this.vel[k] = (v - omega * tmp) * e;
        this.cur[k] = xt + (d + tmp) * e;
      }
      return Object.assign({}, this.cur);
    }
  }
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const lerpRect = (a, b, t) => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, w: a.w + (b.w - a.w) * t, h: a.h + (b.h - a.h) * t });

  const api = { W, H, TRANSITION_S, setPresets, loadPresets, findPreset, resolveLook, normalizeLayout, parseBg, normalizePos, beatSpec,
    applySpec, defaultLook, initialState, transitionSeconds, captureMode, cornerBox, sidePanel, stageRect, frameTarget, Reframer, easeInOut, lerpRect,
    plausiblePerson, visibleFraction, cameraErrorInfo, MIN_PERSON_H, MIN_PERSON_W,
    CROP_PRESETS, normalizeCrop, cameraWindow, cropSource, cropPlacement, windowRadius, cropCentreFromBox, zoomPlacement,
    presets: () => (DOC ? DOC.presets.map(clone) : []) };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.PresenterCore = api;
})(typeof window !== "undefined" ? window : globalThis);
