/* Historical documentary visual system — Stage side (Phase 1.3; Phase 2.1 includes history-carto.js). Loaded by stage.html after fx.js and
   history-contract.js (generated from khordegir/history/contract.py + assets/history/registry.json).

   Stage.history gives historical templates the four things they may use, and nothing else:
   - contract constants (window.HISTORY_CONTRACT, never re-typed here),
   - easing tokens as pure curves (identical to khordegir/history/stage_math.py and to the GSAP eases they name),
   - the normalised map_viewbox [0,1]x[0,1] <-> viewport transform and the camera {x, y, zoom},
   - seeded randomness through Stage.fx.rngFor only, keyed like determinism.seed_key,
   - asset lookup from the registry only (exact id, never substituted, never a URL from the slide).
   No clock, no Math.random: every value is a pure function of the slide data and the seek time.
   Python twin + parity tests: khordegir/history/stage_math.py, tests/test_history_stage.py. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  const HC = root.HISTORY_CONTRACT;
  if (!S) return;
  if (!HC) { if (root.console) console.error("history-core: HISTORY_CONTRACT missing (load stage/history-contract.js first)"); return; }

  // assets live in khordegir/assets/history/, resolved against this script so stage.html (file:// export),
  // the editor's /stage/stage.html iframe and the OBS stage pages all find the same file.
  let assetBase = "../assets/history/";
  try {
    const cs = typeof document !== "undefined" && document.currentScript;
    if (cs && cs.src) assetBase = new URL("../assets/history/", cs.src).href;
  } catch (_) { /* keep the relative base */ }

  const H = S.history = {
    contract: HC,
    engineVersion: HC.engine_version,
    contractVersion: HC.contract_version,
  };

  /* ---------------------------------------------------------------- easing (contract tokens -> pure curves) */
  function powIn(p, n) { let r = 1; for (let i = 0; i < n; i++) r = r * p; return r; }
  const BY_GSAP = {
    "none": (p) => p,
    "sine.inOut": (p) => -(Math.cos(Math.PI * p) - 1) / 2,
    "power2.out": (p) => 1 - powIn(1 - p, 3),
    "power3.inOut": (p) => (p < 0.5 ? powIn(p * 2, 4) / 2 : 1 - powIn((1 - p) * 2, 4) / 2),
    "power4.out": (p) => 1 - powIn(1 - p, 5),
  };
  const EASES = {};
  Object.keys(HC.ease_tokens).forEach((tok) => {
    const fn = BY_GSAP[HC.ease_tokens[tok]];
    if (!fn) throw new Error(`history-core: no curve for easing token '${tok}' (${HC.ease_tokens[tok]})`);
    EASES[tok] = fn;
  });
  H.easeTokens = Object.keys(EASES);
  H.ease = function (token, p) {
    const fn = EASES[token];
    if (!fn) throw new Error(`unknown easing token '${token}' (expected one of ${H.easeTokens.join(", ")})`);
    const q = p <= 0 ? 0 : p >= 1 ? 1 : +p;
    return fn(q);
  };
  H.gsapEase = function (token) {
    if (!Object.prototype.hasOwnProperty.call(HC.ease_tokens, token)) throw new Error(`unknown easing token '${token}'`);
    return HC.ease_tokens[token];
  };

  /* ---------------------------------------------------------------- viewport + camera */
  const CAM = HC.camera;
  H.viewport = function (width, height, mapW, mapH, fit = "cover") {
    if (CAM.fits.indexOf(fit) < 0) throw new Error(`unknown fit '${fit}' (expected ${CAM.fits.join(", ")})`);
    if (Math.min(width, height, mapW, mapH) <= 0) throw new Error("viewport and map sizes must be positive");
    const sx = width / mapW;
    const sy = height / mapH;
    const base = fit === "cover" ? (sx > sy ? sx : sy) : (sx < sy ? sx : sy);
    return { w: +width, h: +height, mw: +mapW, mh: +mapH, base };
  };
  /* Phase 2.4 (HSD 1.10, stage_math.clamp_camera): a viewport with zmin (camera min_zoom) zooms below the cover scale;
     the camera centre only stays on the map (a frame edge may show) */
  H.clampCamera = function (cam, vp) {
    let z = cam && cam.zoom != null ? +cam.zoom : 1;
    const inset = vp.zmin != null;
    const floor = inset ? vp.zmin : CAM.min_zoom;
    z = z < floor ? floor : z > CAM.max_zoom ? CAM.max_zoom : z;
    const s = vp.base * z;
    const out = { zoom: z };
    [["x", vp.w, vp.mw], ["y", vp.h, vp.mh]].forEach(([axis, size, msize]) => {
      const half = size / (2 * s * msize);
      let c = cam && cam[axis] != null ? +cam[axis] : 0.5;
      if (inset) c = c < 0.0 ? 0.0 : c > 1.0 ? 1.0 : c;   // framed inset: the camera centre stays on the map
      else if (half >= 0.5) c = 0.5;
      else if (c < half) c = half;
      else if (c > 1 - half) c = 1 - half;
      out[axis] = c;
    });
    return out;
  };
  H.containZoom = function (vp) {   // stage_math.contain_zoom
    const sx = vp.w / vp.mw, sy = vp.h / vp.mh;
    return (sx < sy ? sx : sy) / (sx > sy ? sx : sy);
  };
  H.viewportWithFloor = function (vp, minZoom) {   // stage_math.viewport_with_floor
    const out = Object.assign({}, vp);
    let z;
    if (minZoom === "contain") z = H.containZoom(vp);
    else if (typeof minZoom === "number" && Number.isFinite(minZoom) && minZoom >= CAM.min_zoom_floor && minZoom < 1) z = minZoom;
    else return out;
    if (z < CAM.min_zoom) out.zmin = z;
    return out;
  };
  H.mapMatrix = function (cam, vp) {
    const s = vp.base * cam.zoom;
    return { scale: s, tx: vp.w / 2 - cam.x * vp.mw * s, ty: vp.h / 2 - cam.y * vp.mh * s };
  };
  H.toViewport = function (u, v, cam, vp) {
    const m = H.mapMatrix(cam, vp);
    return [u * vp.mw * m.scale + m.tx, v * vp.mh * m.scale + m.ty];
  };
  H.fromViewport = function (x, y, cam, vp) {
    const m = H.mapMatrix(cam, vp);
    return [(x - m.tx) / (m.scale * vp.mw), (y - m.ty) / (m.scale * vp.mh)];
  };
  H.cameraAt = function (t, move, vp) {
    const a = H.clampCamera(move.from, vp);
    const b = H.clampCamera(move.to, vp);
    const dur = move.duration_s != null ? +move.duration_s : 0;
    const at = move.at_s != null ? +move.at_s : 0;
    const p = dur <= 0 ? 1 : (t - at) / dur;
    const e = H.ease(move.ease != null ? String(move.ease) : HC.default_ease, p);
    const z = Math.exp(Math.log(a.zoom) + (Math.log(b.zoom) - Math.log(a.zoom)) * e);
    return H.clampCamera({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, zoom: z }, vp);
  };
  H.parseCamera = function (value) {
    const out = { x: 0.5, y: 0.5, zoom: 1 };
    if (!value || typeof value !== "object") return out;
    ["x", "y", "zoom"].forEach((k) => { const v = value[k]; if (typeof v === "number" && Number.isFinite(v)) out[k] = v; });
    return out;
  };

  /* ---------------------------------------------------------------- seeded randomness (Stage.fx only) */
  H.seedKey = function (project, slideNo, seed, scope) {
    return `${project}:${Math.trunc(+slideNo)}:${Math.trunc(+seed)}` + (scope ? `:${scope}` : "");
  };
  H.seedKeyForSlide = function (slide, scope) {
    const m = /^(.*):(-?\d+):(\d+)$/.exec(String((slide && slide._seed) || ""));
    const project = m ? m[1] : "";
    const no = m ? +m[3] : (+(slide && slide._num) || 0);
    const raw = slide && slide.seed;
    const seed = typeof raw === "number" && Number.isFinite(raw) ? raw : 0;
    return H.seedKey(project, no, seed, scope || "");
  };
  H.rng = function (slide, scope) {
    if (!S.fx || typeof S.fx.rngFor !== "function") throw new Error("history-core: Stage.fx.rngFor missing (load stage/fx.js first)");
    return S.fx.rngFor(H.seedKeyForSlide(slide, scope));
  };

  /* ---------------------------------------------------------------- assets (registry only) */
  const ASSETS = {};
  (HC.assets || []).forEach((a) => { ASSETS[a.id] = a; });
  H.assetIds = Object.keys(ASSETS).sort();
  /* Exact lookup: { asset, url } or { error }. Rejected assets are never drawn; nothing is ever substituted. */
  H.asset = function (id) {
    const a = Object.prototype.hasOwnProperty.call(ASSETS, id) ? ASSETS[id] : null;
    if (!a) return { error: `unknown asset id '${id}' (registry: ${H.assetIds.join(", ") || "empty"}); assets are never substituted` };
    if (a.rights_status === "rejected") return { error: `asset '${id}' is rejected in the registry and cannot be shown` };
    return { asset: a, url: assetBase + a.file };
  };

  /* atlas colour: the theme's token, else the contract's explicit default (same rule as contract.ATLAS_TOKENS) */
  H.color = function (token) {
    const c = (S.theme && (S.theme.colors || S.theme.tokens)) || {};
    return c[token] || HC.atlas_tokens[token] || null;
  };

  /* ---------------------------------------------------------------- Phase 5.3 documentary scene transitions
     Twin of history/doc_transitions.py (spec, content_alpha, push_scale, iris_radius, ring_alpha). H.doc.paperRng(s)
     is the project-seeded grain every doc_transition slide draws (the same specks on every slide of one project);
     H.doc.mount(s, A, W, Hh) puts the document paper under the template's content, wraps the content in one HTML
     layer and drives its opacity / scale / iris on every seek. */
  const DTC = HC.doc_transition || { in: ["cut", "carry", "push", "match"], out: ["cut", "clear", "push"], default_s: 0.8, push: 0.08, grain_n: 70, ring: { r: 22, width: 3 } };
  const smooth = (u) => { u = u < 0 ? 0.0 : u > 1 ? 1.0 : u; return u * u * (3 - 2 * u); };
  const parseMaybe = (v) => { if (typeof v === "string") { try { return JSON.parse(v); } catch (_) { return null; } } return v; };
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const D = H.doc = {
    spec(slide) {
      const raw = parseMaybe(slide && slide.doc_transition);
      if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
      let d = raw.duration_s != null ? raw.duration_s : DTC.default_s;
      d = isNum(d) && d > 0 ? +d : DTC.default_s;
      const f = raw.focus;
      const focus = Array.isArray(f) && f.length === 2 && f.every((x) => isNum(x) && x >= 0 && x <= 1) ? [+f[0], +f[1]] : [0.5, 0.5];
      const inn = raw.in != null ? raw.in : "cut", out = raw.out != null ? raw.out : "cut";
      return { in: DTC.in.indexOf(inn) >= 0 ? inn : "cut", out: DTC.out.indexOf(out) >= 0 ? out : "cut", duration_s: d,
        place: typeof raw.place === "string" ? raw.place : null, focus };
    },
    outU(sp, t, duration, fps) {
      if ((sp.out !== "clear" && sp.out !== "push") || duration == null) return 0.0;
      const end = duration - (fps ? 1.0 / fps : 0.0);
      return 1.0 - smooth((end - t) / sp.duration_s);
    },
    alpha(sp, t, duration, fps) {
      if (!sp) return 1.0;
      const a = sp.in === "carry" || sp.in === "push" ? smooth(t / sp.duration_s) : 1.0;
      const b = 1.0 - D.outU(sp, t, duration, fps);
      return a < b ? a : b;
    },
    scale(sp, t, duration, fps) {
      if (!sp) return 1.0;
      let s = 1.0;
      if (sp.in === "push") s = 1.0 - DTC.push * (1.0 - smooth(t / sp.duration_s));
      if (sp.out === "push") s = s * (1.0 + DTC.push * D.outU(sp, t, duration, fps));
      return s;
    },
    iris(sp, t, W, Hh, at) {
      if (!sp || sp.in !== "match") return null;
      const u = smooth(t / sp.duration_s);
      if (u >= 1.0) return null;
      const x = +at[0], y = +at[1];
      let far = 0;
      [[0, 0], [W, 0], [0, Hh], [W, Hh]].forEach(([cx, cy]) => { const d = Math.hypot(x - cx, y - cy); if (d > far) far = d; });
      return u * far;
    },
    ringAlpha(sp, t) { return !sp || sp.in !== "match" ? 0.0 : 1.0 - smooth(t / sp.duration_s); },
    matchAt(slide, W, Hh) {
      const m = parseMaybe(slide && slide._doc_match);
      const v = m && m[`${Math.round(W)}x${Math.round(Hh)}`];
      return Array.isArray(v) && v.length === 2 ? [+v[0], +v[1]] : [W / 2, Hh / 2];
    },
    /* the project-seeded grain: <project>:doc:paper (no slide number, no slide seed) */
    paperRng(slide) {
      const m = /^(.*):(-?\d+):(\d+)$/.exec(String((slide && slide._seed) || ""));
      return S.fx.rngFor(`${m ? m[1] : ""}:doc:paper`);
    },
    /* rng for a template's own paper frame: the shared one with a doc_transition, else the slide's own (unchanged) */
    frameRng(slide) { return D.spec(slide) ? D.paperRng(slide) : H.rng(slide, "paper"); },
    grain(slide, W, Hh) {
      const NS = "http://www.w3.org/2000/svg";
      const r = D.paperRng(slide);
      const g = document.createElementNS(NS, "svg");
      g.setAttribute("viewBox", `0 0 ${W} ${Hh}`); g.setAttribute("width", W); g.setAttribute("height", Hh);
      Object.assign(g.style, { position: "absolute", left: "0px", top: "0px" });
      for (let i = 0; i < DTC.grain_n; i++) {
        const c = document.createElementNS(NS, "circle");
        c.setAttribute("cx", (r() * W).toFixed(2)); c.setAttribute("cy", (r() * Hh).toFixed(2));
        c.setAttribute("r", (0.8 + r() * 1.6).toFixed(2)); c.setAttribute("fill", H.color("atlasInkSoft"));
        c.setAttribute("opacity", (0.08 + r() * 0.12).toFixed(3));
        g.appendChild(c);
      }
      return g;
    },
    mount(slide, A, W, Hh) {
      const sp = D.spec(slide);
      if (!sp || !A || !A.root) return null;
      S._noClipFade = true;   // the clip opens on its own first frame (paper), never on a dip through the theme
      const root = A.root;
      const kids = Array.prototype.slice.call(root.childNodes);
      const paper = document.createElement("div");
      paper.setAttribute("data-doc-paper", "1");
      Object.assign(paper.style, { position: "absolute", left: "0px", top: "0px", width: W + "px", height: Hh + "px",
        overflow: "hidden", background: H.color("atlasPaper") });
      paper.appendChild(D.grain(slide, W, Hh));
      const content = document.createElement("div");
      content.setAttribute("data-doc-content", "1");
      Object.assign(content.style, { position: "absolute", left: "0px", top: "0px", width: W + "px", height: Hh + "px",
        transformOrigin: `${(sp.focus[0] * W).toFixed(2)}px ${(sp.focus[1] * Hh).toFixed(2)}px` });
      kids.forEach((n) => content.appendChild(n));
      root.appendChild(paper);
      root.appendChild(content);
      let ring = null;
      const at = D.matchAt(slide, W, Hh);
      if (sp.in === "match") {
        const k = Math.min(W, Hh) / 1080;
        const rr = DTC.ring.r * k, rw = DTC.ring.width * k;
        ring = document.createElement("div");
        ring.setAttribute("data-doc-ring", "1");
        Object.assign(ring.style, { position: "absolute", left: (at[0] - rr).toFixed(2) + "px", top: (at[1] - rr).toFixed(2) + "px",
          width: (2 * rr).toFixed(2) + "px", height: (2 * rr).toFixed(2) + "px", boxSizing: "border-box",
          border: `${rw.toFixed(2)}px solid ${H.color("atlasInk")}`, borderRadius: "50%" });
        root.appendChild(ring);
      }
      const duration = +slide.duration > 0 ? +slide.duration : null;
      const apply = (t) => {
        const fps = S.fps || 30;
        for (const n of [paper, content, ring]) {
          if (!n || !n.parentNode) continue;
          const par = n.parentNode, nx = n.nextSibling;
          par.removeChild(n); par.insertBefore(n, nx);
        }
        const a = D.alpha(sp, t, duration, fps), sc = D.scale(sp, t, duration, fps), ir = D.iris(sp, t, W, Hh, at);
        content.style.opacity = a.toFixed(4);
        content.style.transform = sc === 1 ? "" : `scale(${sc.toFixed(5)})`;
        content.style.clipPath = ir == null ? "" : `circle(${ir.toFixed(2)}px at ${at[0].toFixed(2)}px ${at[1].toFixed(2)}px)`;
        const ra = D.ringAlpha(sp, t);
        if (ring) ring.style.opacity = ra.toFixed(4);
        S._historyDoc = { in: sp.in, out: sp.out, alpha: a, scale: sc, iris: ir, ring: ring ? ra : null, at };
      };
      apply(0);
      S.onSeek(apply);
      return { spec: sp, paper, content, ring, apply };
    },
  };

  /* Phase 2.1: the cartographic engine (Stage.history.carto) lives in history-carto.js next to this file. It is
     included here, while the page is still parsing, so every Stage page that loads history-core.js (stage.html,
     live_ui/stage.html, obs_stage/index.html) gets it without another <script> tag in those pages. */
  try {
    const cs = typeof document !== "undefined" && document.currentScript;
    if (cs && cs.src && document.readyState === "loading" && !(S.history && S.history.carto)) {
      document.write(`<script src="${new URL("history-carto.js", cs.src).href}?v=${encodeURIComponent(HC.engine_version)}"><\/script>`);
    }
    /* Phase 3.1: the unit engine (Stage.history.units) in history-units.js, included the same way */
    if (cs && cs.src && document.readyState === "loading" && !(S.history && S.history.units)) {
      document.write(`<script src="${new URL("history-units.js", cs.src).href}?v=${encodeURIComponent(HC.engine_version)}"><\/script>`);
    }
    /* Phase 2.3: territory states + transitions (Stage.history.territories) in history-territories.js, the same way */
    if (cs && cs.src && document.readyState === "loading" && !(S.history && S.history.territories)) {
      document.write(`<script src="${new URL("history-territories.js", cs.src).href}?v=${encodeURIComponent(HC.engine_version)}"><\/script>`);
    }
    /* Phase 4.2: the network engine (Stage.history.network) in history-network.js, included the same way */
    if (cs && cs.src && document.readyState === "loading" && !(S.history && S.history.network)) {
      document.write(`<script src="${new URL("history-network.js", cs.src).href}?v=${encodeURIComponent(HC.engine_version)}"><\/script>`);
    }
  } catch (_) { /* node / tests load history-carto.js themselves */ }
})();
