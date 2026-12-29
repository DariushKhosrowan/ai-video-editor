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
