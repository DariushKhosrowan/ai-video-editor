/* Historical documentary visual system — cartographic engine, Stage side (Phase 2.1, engine 1.3.0).
   Included by history-core.js (same folder) right after it, so every Stage page that loads history-core gets it.

   Stage.history.carto: the pure, data-only half of history_map's map mode. Every function is the twin of a Python
   function (same operations, same order) and tests/test_history_map.py runs this file in node and compares:
   - projections + map frame ............ khordegir/history/projection.py
   - feature kinds, layer stack, legend .. khordegir/history/cartography.py   (tables come from HISTORY_CONTRACT.carto)
   - text measuring + label placement ... khordegir/history/labels.py
   - the whole plan of a slide .......... khordegir/history/map_plan.py
   - basemaps: HISTORY_GEODATA (generated stage/history-geodata.js, loaded on demand; never a network URL)
   No clock, no Math.random, no DOM measuring: positions are a pure function of the slide data and the viewport. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  if (!S || !S.history) return;
  const H = S.history;
  const HC = root.HISTORY_CONTRACT;
  const K = HC.carto;
  const LB = K.label;
  const DEG = Math.PI / 180.0;

  let stageBase = "";
  try {
    const cs = typeof document !== "undefined" && document.currentScript;
    if (cs && cs.src) stageBase = new URL("./", cs.src).href;
  } catch (_) { /* relative */ }

  const C = H.carto = { version: HC.engine_version };

  /* ------------------------------------------------------------------ projections (projection.py) */
  function neX(phi) {
    const p2 = phi * phi;
    const p4 = p2 * p2;
    return 0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * p2 * (0.003971 - 0.001529 * p2));
  }
  function neY(phi) {
    const p2 = phi * phi;
    const p6 = p2 * p2 * p2;
    return phi * (1.007226 + 0.015085 * p2 + p6 * (-0.044475 + 0.028874 * p2 - 0.005916 * p2 * p2));
  }
  function neDy(phi) {
    const p2 = phi * phi;
    const p6 = p2 * p2 * p2;
    return 1.007226 + 3 * 0.015085 * p2 + p6 * (7 * -0.044475 + 9 * 0.028874 * p2 - 11 * 0.005916 * p2 * p2);
  }
  C.project = function (projection, lon, lat, centerLon = 0.0, k = 1.0) {
    const lam = (lon - centerLon) * DEG;
    const phi = lat * DEG;
    if (projection === "equirectangular") return [lam * k, phi];
    if (projection === "web_mercator") {
      if (lat > K.mercator_max_lat || lat < -K.mercator_max_lat) throw new Error(`latitude ${lat} is outside web_mercator's ±${K.mercator_max_lat}°`);
      return [lam, Math.log(Math.tan(Math.PI / 4 + phi / 2))];
    }
    if (projection === "natural_earth") return [lam * neX(phi), neY(phi)];
    throw new Error(`unknown projection '${projection}' (expected ${K.projections.join(", ")})`);
  };
  C.unproject = function (projection, x, y, centerLon = 0.0, k = 1.0) {
    if (projection === "equirectangular") return [x / k / DEG + centerLon, y / DEG];
    if (projection === "web_mercator") return [x / DEG + centerLon, (2 * Math.atan(Math.exp(y)) - Math.PI / 2) / DEG];
    if (projection === "natural_earth") {
      let phi = y;
      for (let i = 0; i < K.ne_inverse_steps; i++) phi = phi - (neY(phi) - y) / neDy(phi);
      return [x / neX(phi) / DEG + centerLon, phi / DEG];
    }
    throw new Error(`unknown projection '${projection}'`);
  };
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);

  /* MapFrame: explicit bounds + projection → normalised map_viewbox. Throws on invalid data (lint blocks it first). */
  C.frame = function (spec) {
    if (!spec || typeof spec !== "object") throw new Error("map must be a mapping {projection, bounds}");
    const proj = spec.projection;
    if (K.projections.indexOf(proj) < 0) throw new Error(`unknown projection '${proj}'`);
    const b = spec.bounds;
    if (!Array.isArray(b) || b.length !== 4 || !b.every(isNum)) throw new Error("bounds must be [west, south, east, north]");
    const w = +b[0], s = +b[1], e = +b[2], n = +b[3];
    if (!(w < e) || !(s < n)) throw new Error("bounds must have west < east and south < north");
    const f = { projection: proj, bounds: [w, s, e, n] };
    f.center_lon = spec.center_lon != null ? +spec.center_lon : (w + e) / 2;
    f.standard_parallel = spec.standard_parallel != null ? +spec.standard_parallel : (s + n) / 2;
    f.k = proj === "equirectangular" ? Math.cos(f.standard_parallel * DEG) : 1.0;
    f.graticule_step = spec.graticule_step != null ? +spec.graticule_step : K.default_graticule_step;
    let xs;
    if (proj === "natural_earth") {
      const near = (s <= 0 && 0 <= n) ? 0.0 : (Math.abs(s) < Math.abs(n) ? s : n);
      const far = Math.abs(s) > Math.abs(n) ? s : n;
      xs = [];
      [w, e].forEach((lon) => [near, far].forEach((lat) => xs.push(C.project(proj, lon, lat, f.center_lon, f.k)[0])));
    } else {
      xs = [w, e].map((lon) => C.project(proj, lon, s, f.center_lon, f.k)[0]);
    }
    let x0 = xs[0], x1 = xs[0];
    xs.forEach((x) => { if (x < x0) x0 = x; if (x > x1) x1 = x; });
    f.x0 = x0; f.x1 = x1;
    f.y0 = C.project(proj, w, s, f.center_lon, f.k)[1];
    f.y1 = C.project(proj, w, n, f.center_lon, f.k)[1];
    f.width = K.map_width;
    f.height = K.map_width * ((f.y1 - f.y0) / (f.x1 - f.x0));
    f.toUnit = function (lon, lat) {
      const p = C.project(proj, lon, lat, f.center_lon, f.k);
      return [(p[0] - f.x0) / (f.x1 - f.x0), (f.y1 - p[1]) / (f.y1 - f.y0)];
    };
    f.fromUnit = function (u, v) {
      const x = f.x0 + u * (f.x1 - f.x0);
      const y = f.y1 - v * (f.y1 - f.y0);
      return C.unproject(proj, x, y, f.center_lon, f.k);
    };
    f.describe = () => ({ projection: proj, bounds: f.bounds.slice(), center_lon: f.center_lon, standard_parallel: f.standard_parallel,
      k: f.k, box: [f.x0, f.y0, f.x1, f.y1], size: [f.width, f.height] });
    f.graticule = function () {
      const st = f.graticule_step, sub = st / 8, lines = [];
      const i0 = Math.ceil(w / st), i1 = Math.floor(e / st), j0 = Math.ceil(s / sub), j1 = Math.floor(n / sub);
      for (let i = i0; i <= i1; i++) { const ln = []; for (let j = j0; j <= j1; j++) ln.push([i * st, j * sub]); lines.push(ln); }
      const k0 = Math.ceil(s / st), k1 = Math.floor(n / st), m0 = Math.ceil(w / sub), m1 = Math.floor(e / sub);
      for (let k = k0; k <= k1; k++) { const ln = []; for (let m = m0; m <= m1; m++) ln.push([m * sub, k * st]); lines.push(ln); }
      return lines.filter((ln) => ln.length >= 2);
    };
    return f;
  };

  /* ------------------------------------------------------------------ layers (cartography.py) */
  C.layerStack = function (value) {
    if (value == null) return K.default_layer_order.map((id, i) => ({ id, visible: true, opacity: 1.0, z: i }));
    const out = [], seen = {};
    (Array.isArray(value) ? value : []).forEach((it) => {
      const id = typeof it === "string" ? it : (it && typeof it === "object" && !Array.isArray(it) ? it.id : null);
      if (K.layers.indexOf(id) < 0 || seen[id]) return;
      seen[id] = true;
      const isObj = it && typeof it === "object";
      const vis = isObj && it.visible !== undefined ? it.visible : true;
      const op = isObj && it.opacity !== undefined ? it.opacity : 1.0;
      out.push({ id, visible: vis === true, opacity: isNum(op) && op >= 0 && op <= 1 ? +op : 1.0, z: out.length });
    });
    return out;
  };

  const toUnitFn = (frame, space) => (space === "normalized" || !frame) ? ((x, y) => [+x, +y]) : frame.toUnit;
  C.labelAnchor = function (it, frame) {
    const g = it.geometry || {};
    const f = toUnitFn(frame, g.space || "lonlat");
    if (it.label_at != null) return f(it.label_at[0], it.label_at[1]);
    const t = g.type, c = g.coordinates;
    if (t === "point") return f(c[0], c[1]);
    if (t === "line" || t === "multiline") {
      const lines = t === "line" ? [c] : c;
      let best = lines[0];
      for (let i = 1; i < lines.length; i++) if (lines[i].length > best.length) best = lines[i];
      const m = best[Math.floor(best.length / 2)];
      return f(m[0], m[1]);
    }
    if (t === "polygon" || t === "multipolygon") {
      const rings = t === "polygon" ? [c[0]] : c.map((poly) => poly[0]);
      let bestBox = null, bestArea = -1.0;
      rings.forEach((ring) => {
        const us = ring.map((q) => f(q[0], q[1]));
        let x0 = us[0][0], x1 = us[0][0], y0 = us[0][1], y1 = us[0][1];
        us.forEach(([u, v]) => { if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v; });
        const area = (x1 - x0) * (y1 - y0);
        if (area > bestArea) { bestBox = [x0, y0, x1, y1]; bestArea = area; }
      });
      return [(bestBox[0] + bestBox[2]) / 2, (bestBox[1] + bestBox[3]) / 2];
    }
    return null;
  };
  C.mapItems = function (scene) {
    const items = [];
    (scene.places || []).forEach((pl) => {
      if (pl && typeof pl === "object" && isNum(pl.x) && isNum(pl.y)) {
        items.push({ id: pl.id, kind: K.place_symbol[pl.kind || "city"] || "city", label: pl.label, priority: pl.priority || "primary",
          certainty: pl.certainty, geometry: { type: "point", coordinates: [pl.x, pl.y], space: "normalized" } });
      }
    });
    (scene.features || []).forEach((ft) => {
      if (ft && typeof ft === "object" && Object.prototype.hasOwnProperty.call(K.kinds, ft.kind) && ft.geometry && typeof ft.geometry === "object") {
        items.push(Object.assign({}, ft));
      }
    });
    return items;
  };
  C.labelRequests = function (scene, frame, visible) {
    if (visible.indexOf("labels") < 0) return [];
    const out = [];
    C.mapItems(scene).forEach((it) => {
      const text = it.label;
      if (typeof text !== "string" || !text.trim()) return;
      const spec = K.kinds[it.kind];
      const gtype = (it.geometry || {}).type;
      if (visible.indexOf(spec.layer) < 0 && it.kind !== "annotation") return;
      let cls = it.kind === "capital" ? "point_major" : spec.label;
      if (it.kind === "mountain" && gtype === "point") cls = "point";
      const lc = K.label_classes[cls];
      const pr = it.priority || K.default_priority;
      const anchor = C.labelAnchor(it, frame);
      if (!anchor) return;
      const isPoint = gtype === "point" && K.symbol_kinds.indexOf(it.kind) >= 0;
      const prRank = Object.prototype.hasOwnProperty.call(K.priority_rank, pr) ? K.priority_rank[pr] : K.priority_rank[K.default_priority];
      out.push({ id: String(it.id), text, cls, u: anchor[0], v: anchor[1], rank: prRank + lc.rank,
        mode: isPoint ? "point" : "area", r: isPoint ? (K.symbol_radius[it.kind] != null ? K.symbol_radius[it.kind] : 0.0) : 0.0 });
    });
    return out;
  };
  C.symbolItems = function (scene, frame, visible) {
    const out = [];
    C.mapItems(scene).forEach((it) => {
      const g = it.geometry || {};
      if (g.type !== "point" || K.symbol_kinds.indexOf(it.kind) < 0) return;
      if (visible.indexOf(K.kinds[it.kind].layer) < 0) return;
      const uv = toUnitFn(frame, g.space || "lonlat")(g.coordinates[0], g.coordinates[1]);
      out.push({ id: String(it.id), kind: it.kind, u: uv[0], v: uv[1], r: K.symbol_radius[it.kind], uncertain: K.uncertain.indexOf(it.certainty) >= 0 });
    });
    return out;
  };
  C.legendItems = function (scene, visible, basemap) {
    const present = {};
    let uncertain = false;
    C.mapItems(scene).forEach((it) => {
      present[it.kind] = true;
      if (K.kinds[it.kind].historical && K.uncertain.indexOf(it.certainty) >= 0) uncertain = true;
    });
    if (basemap) K.basemap_kinds.forEach((k) => { present[k] = true; });
    const rows = [];
    const add = (key, layer) => rows.push({ key, layer, text: K.legend_text[key] });
    visible.forEach((lid) => {
      if (["water", "land", "graticule", "labels", "legend"].indexOf(lid) >= 0) return;
      if (lid === "symbols") { ["capital", "city", "port", "fortress", "battle"].forEach((k) => { if (present[k]) add(k, lid); }); return; }
      if (lid === "routes") { ["trade_route", "military_route"].forEach((k) => { if (present[k]) add(k, lid); }); return; }
      if (lid === "territories") { ["empire", "province"].forEach((k) => { if (present[k]) add(k, lid); }); return; }
      const kinds = Object.keys(K.kinds).filter((k) => K.kinds[k].layer === lid);
      if (kinds.some((k) => present[k])) add(lid, lid);
    });
    if (C.routeUncertainPresent(scene, visible)) rows.push({ key: "route_uncertain", layer: "routes", text: K.legend_text.route_uncertain });
    if (uncertain) rows.push({ key: "uncertain", layer: "legend", text: K.legend_text.uncertain });
    return rows;
  };
  C.routeUncertainPresent = function (scene, visible) {   // cartography.route_uncertain_present (Phase 2.2)
    const evs = Array.isArray(scene.events) ? scene.events : [];
    const animated = {};
    evs.forEach((ev) => {
      if (!(ev && typeof ev === "object" && (ev.action === "reveal_route" || ev.action === "follow_route"))) return;
      (Array.isArray(ev.targets) ? ev.targets : [ev.target]).forEach((x) => { if (typeof x === "string") animated[x] = true; });
    });
    return (scene.features || []).some((f) => {
      if (!(f && typeof f === "object" && ["road", "trade_route", "military_route"].indexOf(f.kind) >= 0 && animated[String(f.id)])) return false;
      if (visible.indexOf(K.kinds[f.kind].layer) < 0) return false;
      if (K.uncertain.indexOf(f.certainty) >= 0) return true;
      return (Array.isArray(f.segments) ? f.segments : []).some((sg) => sg && typeof sg === "object" && K.uncertain.indexOf(sg.certainty) >= 0);
    });
  };

  /* ------------------------------------------------------------------ labels (labels.py) */
  C.textWidth = function (text, size, weight = 400, ls = 0.0) {
    const w = K.metrics.weights[String(+weight < 600 ? 400 : 600)];
    const adv = w.advances, fb = w.fallback;
    let units = 0, n = 0;
    for (const ch of String(text)) { units += Object.prototype.hasOwnProperty.call(adv, ch) ? adv[ch] : fb; n += 1; }
    let out = units * size / K.metrics.upm;
    if (n > 1 && ls) out = out + ls * size * (n - 1);
    return out;
  };
  C.labelBoxSize = function (text, cls) {
    const lc = K.label_classes[cls];
    return [C.textWidth(text, lc.size, lc.weight, lc.ls) + 2 * LB.pad, lc.size * LB.line_height + 2 * LB.pad];
  };
  function slot(s, x, y, w, h, r) {
    const d = r + LB.gap, k = d * 0.7;
    switch (s) {
      case "E": return [x + d, y - h / 2];
      case "W": return [x - d - w, y - h / 2];
      case "NE": return [x + k, y - k - h];
      case "SE": return [x + k, y + k];
      case "NW": return [x - k - w, y - k - h];
      case "SW": return [x - k - w, y + k];
      case "N": return [x - w / 2, y - d - h];
      case "S": return [x - w / 2, y + d];
      case "C": return [x - w / 2, y - h / 2];
      case "CN": return [x - w / 2, y - h / 2 - h];
      default: return [x - w / 2, y - h / 2 + h];
    }
  }
  const hit = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
  C.place = function (requests, width, height, obstacles = [], rest = null) {
    if (rest != null) return placeTravel(requests, width, height, obstacles, rest);
    const order = requests.slice().sort((a, b) => (a.rank - b.rank) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const taken = obstacles.map((o) => o.map((bx) => bx.slice()));
    const M = LB.margin;
    return order.map((q) => {
      const [w, h] = C.labelBoxSize(q.text, q.cls);
      const slots = q.mode === "point" ? LB.point_slots : LB.area_slots;
      for (const s of slots) {
        const [ox, oy] = slot(s, 0.0, 0.0, w, h, q.r);
        const boxes = [];
        let ok = true;
        for (let k = 0; k < q.pts.length; k++) {
          const bx = q.pts[k][0] + ox, by = q.pts[k][1] + oy;
          if (bx < M || by < M || bx + w > width - M || by + h > height - M) { ok = false; break; }
          const box = [bx, by, w, h];
          if (taken.some((t) => hit(box, t[k]))) { ok = false; break; }
          boxes.push(box);
        }
        if (ok) {
          taken.push(boxes);
          return { id: q.id, placed: true, slot: s, x: boxes[0][0], y: boxes[0][1], w, h, dx: ox, dy: oy };
        }
      }
      return { id: q.id, placed: false, slot: null, x: 0.0, y: 0.0, w, h, dx: 0.0, dy: 0.0 };
    });
  };
  /* Phase 2.2 (labels._place_travel): a sample constrains only a visible box; at a rest sample it must be inside the safe frame */
  function placeTravel(requests, width, height, obstacles, rest) {
    const order = requests.slice().sort((a, b) => (a.rank - b.rank) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const taken = obstacles.map((o) => o.map((bx) => bx.slice()));
    const M = LB.margin;
    return order.map((q) => {
      const [w, h] = C.labelBoxSize(q.text, q.cls);
      const slots = q.mode === "point" ? LB.point_slots : LB.area_slots;
      for (const s of slots) {
        const [ox, oy] = slot(s, 0.0, 0.0, w, h, q.r);
        const boxes = [];
        let ok = true;
        for (let k = 0; k < q.pts.length; k++) {
          const bx = q.pts[k][0] + ox, by = q.pts[k][1] + oy;
          const box = [bx, by, w, h];
          boxes.push(box);
          if (!(bx < width && by < height && bx + w > 0 && by + h > 0)) continue;
          if (rest[k] && (bx < M || by < M || bx + w > width - M || by + h > height - M)) { ok = false; break; }
          if (taken.some((t) => hit(box, t[k]))) { ok = false; break; }
        }
        if (ok) {
          taken.push(boxes);
          return { id: q.id, placed: true, slot: s, x: boxes[0][0], y: boxes[0][1], w, h, dx: ox, dy: oy };
        }
      }
      return { id: q.id, placed: false, slot: null, x: 0.0, y: 0.0, w, h, dx: 0.0, dy: 0.0 };
    });
  }
  C.symbolBoxes = (syms) => syms.map((s) => s.pts.map(([x, y]) => [x - s.r - 3, y - s.r - 3, 2 * s.r + 6, 2 * s.r + 6]));
  C.legendBox = function (rows, title, position, width, height) {
    if (!rows.length) return null;
    const L = LB.legend;
    if (K.legend_positions.indexOf(position) < 0) position = K.legend_positions[0];
    let tw = 0.0;
    rows.forEach((r) => { const x = C.textWidth(r.text, L.text_size, 400); if (x > tw) tw = x; });
    let th = 0.0;
    if (title) th = C.textWidth(title, L.title_size, 600, 0.08);
    let w = L.pad * 2 + L.swatch + 12 + tw;
    if (th + L.pad * 2 > w) w = th + L.pad * 2;
    const h = L.pad * 2 + rows.length * L.row + (title ? L.title_size * 1.6 : 0);
    const x = /right$/.test(position) ? width - L.margin - w : L.margin;
    const y = /^bottom/.test(position) ? height - L.margin - h : L.margin;
    return [x, y, w, h];
  };
  C.cartoucheBox = function (title, periodLabel) {
    const T = LB.cartouche;
    if (!title && !periodLabel) return null;
    let w = 0.0, h = T.pad_top + T.pad_bottom;
    if (title) { w = C.textWidth(title, T.title, 600); h = h + T.title * 1.1; }
    if (periodLabel) {
      const pw = C.textWidth(periodLabel.toUpperCase(), T.period, 400, T.period_ls);
      if (pw > w) w = pw;
      h = h + 6 + T.period * 1.2;
    }
    return [T.left, T.top, w + 2 * T.pad_x + 8, h + 8];
  };

  /* Phase 2.4 vertical layout (labels.py PORTRAIT, wrap_lines / cartouche_portrait / legend_portrait) */
  C.wrapLines = function (text, size, weight, ls, maxW) {
    const words = String(text).split(" ").filter((w) => w !== "");
    const lines = [];
    let cur = "";
    words.forEach((w) => {
      const cand = cur === "" ? w : cur + " " + w;
      if (cur !== "" && C.textWidth(cand, size, weight, ls) > maxW) { lines.push(cur); cur = w; } else cur = cand;
    });
    if (cur !== "") lines.push(cur);
    return lines;
  };
  C.cartouchePortrait = function (title, periodLabel, width) {
    const T = LB.cartouche, P = LB.portrait;
    if (!title && !periodLabel) return null;
    const maxW = width - 2 * P.side - 2 * T.pad_x - 8;
    const tl = title ? C.wrapLines(title, T.title, 600, 0.0, maxW) : [];
    const pl = periodLabel ? C.wrapLines(periodLabel.toUpperCase(), T.period, 400, T.period_ls, maxW) : [];
    let w = 0.0, h = T.pad_top + T.pad_bottom;
    tl.forEach((ln) => { const x = C.textWidth(ln, T.title, 600); w = x > w ? x : w; });
    h = h + T.title * 1.1 * tl.length;
    pl.forEach((ln) => { const x = C.textWidth(ln, T.period, 400, T.period_ls); w = x > w ? x : w; });
    if (pl.length) h = h + 6 + T.period * 1.2 * pl.length;
    return { box: [P.side, P.top, w + 2 * T.pad_x + 8, h + 8], title_lines: tl, period_lines: pl };
  };
  C.legendPortrait = function (rows, title, position, width, height) {
    if (!rows.length) return null;
    const L = LB.legend, P = LB.portrait;
    if (K.legend_positions.indexOf(position) < 0) position = K.legend_positions[0];
    let tw = 0.0;
    rows.forEach((r) => { const x = C.textWidth(r.text, L.text_size, 400); tw = x > tw ? x : tw; });
    const th = title ? C.textWidth(title, L.title_size, 600, 0.08) : 0.0;
    const head = title ? L.title_size * 1.6 : 0.0;
    const col = L.swatch + 12 + tw;
    let cols = 1, w = L.pad * 2 + col, h = L.pad * 2 + rows.length * L.row + head;
    const w2 = L.pad * 2 + 2 * col + P.legend_col_gap;
    if (h > P.legend_max_h * height && rows.length > 1 && w2 <= width - 2 * P.side) {
      cols = 2; w = w2; h = L.pad * 2 + Math.floor((rows.length + 1) / 2) * L.row + head;
    }
    if (th + L.pad * 2 > w) w = th + L.pad * 2;
    const x = /right$/.test(position) ? width - P.side - w : P.side;
    const y = /^bottom/.test(position) ? height - P.bottom - h : P.top;
    return { box: [x, y, w, h], cols, col_w: col };
  };

  /* ------------------------------------------------------------------ camera choreography (choreo.py, Phase 2.2) */
  const CHO = K.choreo;
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  C.positions = function (g) {   // cartography.positions
    const c = g.coordinates, out = [];
    const add = (q) => out.push([+q[0], +q[1]]);
    switch (g.type) {
      case "point": add(c); break;
      case "line": c.forEach(add); break;
      case "multiline": c.forEach((l) => l.forEach(add)); break;
      case "polygon": c.forEach((r) => r.forEach(add)); break;
      case "multipolygon": c.forEach((pl) => pl.forEach((r) => r.forEach(add))); break;
      default: break;
    }
    return out;
  };
  const CH = C.choreo = {};
  CH.isChoreography = (cam) => isObj(cam) && ("start" in cam || "keyframes" in cam);
  CH.itemPositions = function (scene, frame) {
    const out = {};
    (scene.places || []).forEach((pl) => {
      if (isObj(pl) && isNum(pl.x) && isNum(pl.y) && pl.id != null) out[String(pl.id)] = [[+pl.x, +pl.y]];
    });
    (scene.features || []).forEach((ft) => {
      if (!(isObj(ft) && isObj(ft.geometry) && ft.id != null)) return;
      let pts;
      try { pts = C.positions(ft.geometry); } catch (_) { return; }
      const f = toUnitFn(frame, ft.geometry.space || "lonlat");
      try { out[String(ft.id)] = pts.map(([x, y]) => f(x, y)); } catch (_) { /* lint reports it */ }
    });
    return out;
  };
  CH.bbox = function (pts) {
    if (!pts.length) return null;
    let x0 = pts[0][0], x1 = pts[0][0], y0 = pts[0][1], y1 = pts[0][1];
    pts.forEach(([u, v]) => { if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v; });
    return [x0, y0, x1, y1];
  };
  /* Phase 2.4 (choreo.py _resolve_inset): fit / focus inside the free rect [x0, y0, x1, y1] (the viewport minus the
     fixed boxes), the targets' centre at the rect's centre */
  CH.resolveInset = function (v, prev, pos, vp, free) {
    let x = prev.x, y = prev.y, z = prev.zoom;
    const pts = [];
    if (v.fit != null) (Array.isArray(v.fit) ? v.fit : []).forEach((i) => { (pos[String(i)] || []).forEach((q) => pts.push(q)); });
    else (pos[String(v.focus)] || []).forEach((q) => pts.push(q));
    const b = CH.bbox(pts);
    if (!b) return H.clampCamera({ x, y, zoom: z }, vp);
    const rw = free[2] - free[0], rh = free[3] - free[1];
    if (v.fit != null) {
      const pad = isNum(v.padding) ? +v.padding : CHO.default_fit_padding;
      const bw = (b[2] - b[0]) * vp.mw * vp.base, bh = (b[3] - b[1]) * vp.mh * vp.base;
      const zx = bw > 0 ? (rw - 2 * pad) / bw : null, zy = bh > 0 ? (rh - 2 * pad) / bh : null;
      if (zx !== null && zy !== null) z = zx < zy ? zx : zy;
      else if (zx !== null) z = zx;
      else if (zy !== null) z = zy;
    }
    if (isNum(v.zoom)) z = +v.zoom;
    const floor = vp.zmin != null ? vp.zmin : HC.camera.min_zoom;
    z = z < floor ? floor : z > HC.camera.max_zoom ? HC.camera.max_zoom : z;
    const s = vp.base * z;
    const cx = (free[0] + free[2]) / 2, cy = (free[1] + free[3]) / 2;
    x = (b[0] + b[2]) / 2 - (cx - vp.w / 2) / (vp.mw * s);
    y = (b[1] + b[3]) / 2 - (cy - vp.h / 2) / (vp.mh * s);
    return H.clampCamera({ x, y, zoom: z }, vp);
  };
  CH.resolveView = function (view, prev, pos, vp, free) {
    const v = isObj(view) ? view : {};
    let x = prev.x, y = prev.y, z = prev.zoom;
    if (v.inset === "boxes" && (v.fit != null || v.focus != null)) return CH.resolveInset(v, prev, pos, vp, free || [0, 0, vp.w, vp.h]);
    if (v.fit != null) {
      const pts = [];
      (Array.isArray(v.fit) ? v.fit : []).forEach((i) => { (pos[String(i)] || []).forEach((q) => pts.push(q)); });
      const b = CH.bbox(pts);
      if (b) {
        const pad = isNum(v.padding) ? +v.padding : CHO.default_fit_padding;
        x = (b[0] + b[2]) / 2;
        y = (b[1] + b[3]) / 2;
        const bw = (b[2] - b[0]) * vp.mw * vp.base, bh = (b[3] - b[1]) * vp.mh * vp.base;
        const zx = bw > 0 ? (vp.w - 2 * pad) / bw : null, zy = bh > 0 ? (vp.h - 2 * pad) / bh : null;
        if (zx !== null && zy !== null) z = zx < zy ? zx : zy;
        else if (zx !== null) z = zx;
        else if (zy !== null) z = zy;
        if (isNum(v.zoom)) z = +v.zoom;
      }
    } else if (v.focus != null) {
      const b = CH.bbox(pos[String(v.focus)] || []);
      if (b) { x = (b[0] + b[2]) / 2; y = (b[1] + b[3]) / 2; }
      if (isNum(v.zoom)) z = +v.zoom;
    } else {
      if (isNum(v.x)) x = +v.x;
      if (isNum(v.y)) y = +v.y;
      if (isNum(v.zoom)) z = +v.zoom;
    }
    return H.clampCamera({ x, y, zoom: z }, vp);
  };
  CH.eventStart = (ev) => (isNum(ev.at_s) ? +ev.at_s : isNum(ev.fallback_s) ? +ev.fallback_s : 0.0);
  CH.eventWindow = function (ev) {
    const t0 = CH.eventStart(ev);
    const d = isNum(ev.duration_s) ? +ev.duration_s : 0.0;
    let extra = 0.0;
    if (Array.isArray(ev.targets) && ev.targets.length > 1 && isNum(ev.stagger_s)) extra = +ev.stagger_s * (ev.targets.length - 1);
    return [t0, t0 + extra + d];
  };
  CH.eventWindows = function (events) {
    const out = {};
    (Array.isArray(events) ? events : []).forEach((ev) => {
      if (isObj(ev) && typeof ev.id === "string" && !Object.prototype.hasOwnProperty.call(out, ev.id)) out[ev.id] = CH.eventWindow(ev);
    });
    return out;
  };
  CH.keyframeStart = function (kf, windows) {
    if (isNum(kf.at_s)) return +kf.at_s;
    if (kf.on != null) {
      const w = Object.prototype.hasOwnProperty.call(windows, String(kf.on)) ? windows[String(kf.on)] : [0.0, 0.0];
      let t = kf.on_edge === "end" ? w[1] : w[0];
      if (isNum(kf.delay_s)) t = t + +kf.delay_s;
      return t;
    }
    if (isNum(kf.fallback_s)) return +kf.fallback_s;
    return 0.0;
  };
  CH.interp = function (a, b, e, vp) {
    const z = Math.exp(Math.log(a.zoom) + (Math.log(b.zoom) - Math.log(a.zoom)) * e);
    return H.clampCamera({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, zoom: z }, vp);
  };
  /* Phase 3.2 hooks (choreo.py build_track): posAt(t) → {id: points} of moving units merged over the static positions;
     extraWindows {id: [start, end]} (battle phases) a keyframe may start "on" (events win a shared id) */
  const posMerged = (pos, posAt, t) => (posAt ? Object.assign({}, pos, posAt(t)) : pos);
  CH.buildTrack = function (camera, scene, frame, vp, follow, posAt, extraWindows, free) {
    const cam = isObj(camera) ? camera : {};
    const pos = CH.itemPositions(scene, frame);
    const windows = Object.assign({}, extraWindows || {}, CH.eventWindows(scene.events));
    const start = CH.resolveView(cam.start, H.clampCamera({ x: 0.5, y: 0.5, zoom: 1.0 }, vp), posMerged(pos, posAt, 0.0), vp, free);
    const pending = [];
    (Array.isArray(cam.keyframes) ? cam.keyframes : []).forEach((kf, i) => {
      if (!isObj(kf)) return;
      const t0 = CH.keyframeStart(kf, windows);
      const d = isNum(kf.duration_s) && +kf.duration_s > 0 ? +kf.duration_s : 0.0;
      let ease = kf.ease != null ? String(kf.ease) : HC.default_ease;
      if (!Object.prototype.hasOwnProperty.call(HC.ease_tokens, ease)) ease = HC.default_ease;
      pending.push([t0, pending.length, { kind: "move", id: String(kf.id || `keyframe.${i}`), t0, t1: t0 + d, ease, _to: kf.to }]);
    });
    (follow || []).forEach((seg) => pending.push([seg.t0, pending.length, seg]));
    pending.sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
    const segs = [];
    let prev = start;
    pending.forEach(([, , s0]) => {
      const seg = Object.assign({}, s0);
      seg.from = prev;
      if (seg.kind === "move") { seg.to = CH.resolveView(seg._to, prev, posMerged(pos, posAt, seg.t1), vp, free); delete seg._to; prev = seg.to; }
      else prev = RT.finishFollow(seg, prev, vp).end_view;
      segs.push(seg);
    });
    return { start, segs };
  };
  CH.cameraAt = function (t, track, vp) {
    let cam = track.start;
    for (const seg of track.segs) {
      if (t < seg.t0) break;
      if (t >= seg.t1) { cam = seg.kind === "move" ? seg.to : seg.end_view; continue; }
      if (seg.kind === "move") return CH.interp(seg.from, seg.to, H.ease(seg.ease, (t - seg.t0) / (seg.t1 - seg.t0)), vp);
      return RT.followCamera(t, seg, vp);
    }
    return cam;
  };
  function sampleZoom(za, zb, e) {
    const zm = Math.sqrt(za * zb);
    if (e === 0.5) return zm;
    if (e === 0.25) return Math.sqrt(za * zm);
    return Math.sqrt(zm * zb);
  }
  CH.samples = function (track, vp) {
    const out = [[track.start, true]];
    track.segs.forEach((seg) => {
      if (seg.kind === "move") {
        const a = seg.from, b = seg.to;
        CHO.sample_eases.forEach((e) => {
          out.push([H.clampCamera({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, zoom: sampleZoom(a.zoom, b.zoom, e) }, vp), false]);
        });
        out.push([b, true]);
      } else RT.followSamples(seg, vp).forEach((r) => out.push(r));
    });
    return out;
  };
  /* choreo.py track_sample_windows: the time span [ta, tb] each sample of CH.samples stands for (same order) */
  CH.sampleWindows = function (track, vp) {
    const starts = track.segs.map((s) => s.t0).concat([Infinity]);
    const out = [[0.0, starts[0]]];
    track.segs.forEach((seg, i) => {
      const n = seg.kind === "move" ? CHO.sample_eases.length + 1 : RT.followSamples(seg, vp).length;
      for (let k = 0; k < n - 1; k++) out.push([seg.t0, seg.t1]);
      out.push([seg.t1, starts[i + 1] > seg.t1 ? starts[i + 1] : seg.t1]);
    });
    return out;
  };
  CH.trackEnd = (track) => track.segs.reduce((m, s) => (s.t1 > m ? s.t1 : m), 0.0);

  /* ------------------------------------------------------------------ route animation (routes.py, Phase 2.2) */
  const RK = K.routes;
  const RT = C.routes = {};
  RT.parts = function (item, frame, mw, mh) {
    const g = item.geometry || {};
    const f = toUnitFn(frame, g.space || "lonlat");
    const c = g.coordinates;
    const lines = g.type === "line" ? [c] : g.type === "multiline" ? c : [];
    return lines.map((ln) => ln.map((q) => { const uv = f(q[0], q[1]); return [uv[0] * mw, uv[1] * mh]; }));
  };
  RT.measure = function (parts) {
    const pts = [], gap = [];
    parts.forEach((part) => part.forEach((p, i) => { if (pts.length) gap.push(i === 0); pts.push([+p[0], +p[1]]); }));
    const seg = [], cum = [0.0];
    for (let j = 0; j < pts.length - 1; j++) {
      let L;
      if (gap[j]) L = 0.0;
      else { const dx = pts[j + 1][0] - pts[j][0], dy = pts[j + 1][1] - pts[j][1]; L = Math.sqrt(dx * dx + dy * dy); }
      seg.push(L);
      cum.push(cum[j] + L);
    }
    return { pts, seg, gap, cum, total: cum[cum.length - 1] };
  };
  RT.pointAt = function (r, a) {
    const total = r.total;
    a = a <= 0 ? 0.0 : a >= total ? total : a;
    const seg = r.seg, cum = r.cum, pts = r.pts;
    let last = -1;
    for (let j = 0; j < seg.length; j++) if (seg[j] > 0) last = j;
    if (last < 0) { const p = pts.length ? pts[0] : [0.0, 0.0]; return [p[0], p[1], 1.0, 0.0]; }
    for (let j = 0; j < seg.length; j++) {
      const L = seg[j];
      if (L <= 0) continue;
      if (a <= cum[j] + L || j === last) {
        let t = (a - cum[j]) / L;
        t = t < 0 ? 0.0 : t > 1 ? 1.0 : t;
        const [x0, y0] = pts[j], [x1, y1] = pts[j + 1];
        return [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (x1 - x0) / L, (y1 - y0) / L];
      }
    }
    return [pts[0][0], pts[0][1], 1.0, 0.0];
  };
  RT.nearest = function (r, x, y) {
    const seg = r.seg, cum = r.cum, pts = r.pts;
    if (pts.length === 1 || !seg.some((L) => L > 0)) { const dx = x - pts[0][0], dy = y - pts[0][1]; return [0.0, Math.sqrt(dx * dx + dy * dy)]; }
    let bestS = 0.0, bestD2 = null;
    for (let j = 0; j < seg.length; j++) {
      const L = seg[j];
      if (L <= 0) continue;
      const x0 = pts[j][0], y0 = pts[j][1], ex = pts[j + 1][0] - x0, ey = pts[j + 1][1] - y0;
      let t = ((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey);
      t = t < 0 ? 0.0 : t > 1 ? 1.0 : t;
      const qx = x0 + ex * t, qy = y0 + ey * t;
      const d2 = (x - qx) * (x - qx) + (y - qy) * (y - qy);
      if (bestD2 === null || d2 < bestD2) { bestD2 = d2; bestS = cum[j] + L * t; }
    }
    return [bestS, Math.sqrt(bestD2)];
  };
  RT.segmentCertainty = function (item, nseg) {
    const cert = []; for (let j = 0; j < nseg; j++) cert.push(item.certainty === undefined ? null : item.certainty);
    (Array.isArray(item.segments) ? item.segments : []).forEach((sg) => {
      if (!isObj(sg) || !Number.isInteger(sg.from) || !Number.isInteger(sg.to)) return;
      for (let j = Math.max(0, sg.from); j < Math.min(nseg, sg.to); j++) cert[j] = sg.certainty !== undefined ? sg.certainty : cert[j];
    });
    return cert;
  };
  RT.runs = function (r, cert) {
    const out = [];
    let cur = null;
    for (let j = 0; j < r.seg.length; j++) {
      if (r.gap[j]) { cur = null; continue; }
      if (cur !== null && cur.certainty === cert[j]) { cur.b = j + 1; continue; }
      cur = { a: j, b: j + 1, certainty: cert[j], uncertain: K.uncertain.indexOf(cert[j]) >= 0 };
      out.push(cur);
    }
    return out;
  };
  RT.partial = function (r, run, a) {
    const cum = r.cum, pts = r.pts;
    if (a <= cum[run.a]) return [];
    const out = [pts[run.a]];
    for (let k = run.a + 1; k <= run.b; k++) {
      if (cum[k] <= a) out.push(pts[k]);
      else { const p = RT.pointAt(r, a); out.push([p[0], p[1]]); break; }
    }
    return out;
  };
  RT.chevrons = function (r, spacing = RK.chevron_spacing) {
    const out = [];
    for (let k = 0; ; k++) {
      const s = spacing / 2 + k * spacing;
      if (s >= r.total) break;
      out.push([s].concat(RT.pointAt(r, s)));
    }
    return out;
  };
  RT.windows = function (events, ids) {
    const out = {};
    const evs = (Array.isArray(events) ? events : []).filter(isObj);
    RK.actions.forEach((action) => evs.forEach((ev) => {
      if (ev.action !== action) return;
      const tg = Array.isArray(ev.targets) ? ev.targets : [ev.target];
      const st = isNum(ev.stagger_s) ? +ev.stagger_s : 0.0;
      const t0 = CH.eventStart(ev);
      const dur = isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : 0.0;
      const ease = Object.prototype.hasOwnProperty.call(HC.ease_tokens, ev.ease) ? ev.ease : HC.default_ease;
      const style = Object.assign({}, RK.style_defaults);
      if (isObj(ev.route_style)) RK.style_keys.forEach((k) => {
        const v = ev.route_style[k];
        if (k === "trail_px" && isNum(v)) style[k] = +v;
        else if (k !== "trail_px" && typeof v === "boolean") style[k] = v;
      });
      tg.forEach((rid, k) => {
        if (typeof rid !== "string" || ids.indexOf(rid) < 0 || Object.prototype.hasOwnProperty.call(out, rid)) return;
        out[rid] = { t0: t0 + st * k, dur, ease, event: String(ev.id), style };
      });
    }));
    return out;
  };
  RT.progress = (win, t) => (win.dur <= 0 ? (t >= win.t0 ? 1.0 : 0.0) : H.ease(win.ease, (t - win.t0) / win.dur));
  RT.passTime = function (win, frac) {
    if (win.dur <= 0 || frac <= 0) return win.t0;
    let lo = 0.0, hi = 1.0;
    for (let i = 0; i < RK.pass_steps; i++) { const mid = (lo + hi) / 2; if (H.ease(win.ease, mid) >= frac) hi = mid; else lo = mid; }
    return win.t0 + hi * win.dur;
  };
  RT.animatedIds = function (events) {
    const out = [];
    (Array.isArray(events) ? events : []).forEach((ev) => {
      if (!isObj(ev) || RK.actions.indexOf(ev.action) < 0) return;
      (Array.isArray(ev.targets) ? ev.targets : [ev.target]).forEach((x) => { if (typeof x === "string" && out.indexOf(x) < 0) out.push(x); });
    });
    return out;
  };
  RT.plan = function (scene, frame, mw, mh) {
    const want = RT.animatedIds(scene.events);
    const feats = (scene.features || []).filter((f) => isObj(f) && RK.kinds.indexOf(f.kind) >= 0 && want.indexOf(String(f.id)) >= 0
      && isObj(f.geometry) && (f.geometry.type === "line" || f.geometry.type === "multiline"));
    const wins = RT.windows(scene.events, feats.map((f) => String(f.id)));
    const pos = CH.itemPositions(scene, frame);
    const out = [];
    feats.forEach((f) => {
      const rid = String(f.id);
      const r = RT.measure(RT.parts(f, frame, mw, mh));
      if (r.total <= 0 || !Object.prototype.hasOwnProperty.call(wins, rid)) return;
      const win = wins[rid];
      const cert = RT.segmentCertainty(f, r.seg.length);
      const wps = [];
      (Array.isArray(f.waypoints) ? f.waypoints : []).forEach((wid) => {
        const p = pos[String(wid)];
        if (!p || !p.length) return;
        const [s, d] = RT.nearest(r, p[0][0] * mw, p[0][1] * mh);
        wps.push({ id: String(wid), s, d, t: RT.passTime(win, s / r.total) });
      });
      let label = null;
      if (typeof f.label === "string" && f.label.trim()) {
        const anc = C.labelAnchor(f, frame);
        if (anc) { const [s] = RT.nearest(r, anc[0] * mw, anc[1] * mh); label = { s, t: RT.passTime(win, s / r.total) }; }
      }
      out.push({ id: rid, kind: f.kind, certainty: f.certainty === undefined ? null : f.certainty, geo: r, cert,
        runs: RT.runs(r, cert), chevrons: RT.chevrons(r), win, waypoints: wps, label, end: win.t0 + win.dur });
    });
    return out;
  };
  RT.followSegments = function (scene, routes) {
    const byId = {};
    routes.forEach((r) => { byId[r.id] = r; });
    const out = [];
    (scene.events || []).forEach((ev, i) => {
      if (!(isObj(ev) && ev.action === "follow_route")) return;
      const r = Object.prototype.hasOwnProperty.call(byId, String(ev.target)) ? byId[String(ev.target)] : null;
      if (!r) return;
      const t0 = CH.eventStart(ev);
      const dur = isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : 0.0;
      const off = Array.isArray(ev.offset) && ev.offset.length === 2 && ev.offset.every(isNum) ? [+ev.offset[0], +ev.offset[1]] : [0.0, 0.0];
      const blend = isNum(ev.blend_s) ? +ev.blend_s : RK.default_blend_s;
      out.push({ kind: "follow", id: String(ev.id || `follow.${i}`), t0, t1: t0 + dur, route: r.id,
        zoom: isNum(ev.zoom) ? +ev.zoom : null, offset: off, smooth: isNum(ev.smooth) ? +ev.smooth : RK.default_smooth,
        blend: blend < dur ? blend : dur, win: r.win, geo: { pts: r.geo.pts, seg: r.geo.seg, cum: r.geo.cum, total: r.geo.total } });
    });
    return out;
  };
  RT.followPoint = function (seg, p) {
    const g = seg.geo;
    const a = p * g.total;
    if (seg.smooth <= 0) { const q = RT.pointAt(g, a); return [q[0], q[1]]; }
    const N = RK.smooth_samples, h = (N - 1) / 2, w = seg.smooth * g.total;
    let sx = 0.0, sy = 0.0;
    for (let k = 0; k < N; k++) { const q = RT.pointAt(g, a + (k - h) / h * w); sx = sx + q[0]; sy = sy + q[1]; }
    return [sx / N, sy / N];
  };
  RT.followView = function (seg, p, vp) {
    const [x, y] = RT.followPoint(seg, p);
    const z = seg.zoom, s = vp.base * z;
    return H.clampCamera({ x: x / vp.mw - seg.offset[0] * vp.w / (s * vp.mw), y: y / vp.mh - seg.offset[1] * vp.h / (s * vp.mh), zoom: z }, vp);
  };
  RT.finishFollow = function (seg, prev, vp) {
    if (seg.zoom === null) seg.zoom = prev.zoom;
    seg.zoom = H.clampCamera({ zoom: seg.zoom }, vp).zoom;
    seg.end_view = RT.followView(seg, RT.progress(seg.win, seg.t1), vp);
    return seg;
  };
  RT.followCamera = function (t, seg, vp) {
    const F = RT.followView(seg, RT.progress(seg.win, t), vp);
    if (seg.blend > 0 && t < seg.t0 + seg.blend) return CH.interp(seg.from, F, H.ease(RK.blend_ease, (t - seg.t0) / seg.blend), vp);
    return F;
  };
  RT.followSamples = function (seg, vp) {
    const p0 = RT.progress(seg.win, seg.t0), p1 = RT.progress(seg.win, seg.t1);
    const out = [];
    const first = RT.followView(seg, p0, vp);
    if (seg.blend > 0) {
      const a = seg.from;
      out.push([H.clampCamera({ x: (a.x + first.x) / 2, y: (a.y + first.y) / 2, zoom: Math.sqrt(a.zoom * first.zoom) }, vp), false]);
    }
    const N = RK.follow_samples;
    for (let k = 0; k <= N; k++) out.push([RT.followView(seg, p0 + (p1 - p0) * k / N, vp), k === N]);
    return out;
  };
  C.legacyAsChoreography = function (camera) {
    const raw = isObj(camera) ? camera : {};
    const out = { start: H.parseCamera(raw.from || raw.to), keyframes: [] };
    const d = raw.duration_s;
    if (raw.to != null && isNum(d) && d > 0) {
      out.keyframes.push({ id: "camera.move", to: H.parseCamera(raw.to), at_s: raw.at_s !== undefined ? raw.at_s : 0, duration_s: d,
        ease: raw.ease !== undefined ? raw.ease : HC.default_ease });
    }
    return out;
  };

  /* ------------------------------------------------------------------ the whole plan (map_plan.py) */
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
  /* Phase 2.4 (HSD 1.10, map_plan.py): per-format cameras, zoom floor, the free band for `inset: boxes` views */
  C.formatOf = function (width, height) {
    const F = HC.formats;
    for (const k of Object.keys(F)) { if (F[k][0] * height === F[k][1] * width) return k; }
    return null;
  };
  C.activeCamera = function (slide, width, height) {
    const cf = parse(slide.camera_formats);
    if (isObj(cf)) {
      const fmt = C.formatOf(width, height);
      if (fmt !== null && Object.prototype.hasOwnProperty.call(cf, fmt)) return parse(cf[fmt]);
    }
    return parse(slide.camera);
  };
  /* Phase 2.4 (HSD 1.11, map_plan.py apply_label_formats): label_formats[format][id] = {label, priority} */
  C.applyLabelFormats = function (reqs, slide, width, height) {
    const lf = parse(slide.label_formats);
    if (!isObj(lf)) return;
    const fmt = C.formatOf(width, height);
    const over = fmt !== null && Object.prototype.hasOwnProperty.call(lf, fmt) ? parse(lf[fmt]) : null;
    if (!isObj(over)) return;
    reqs.forEach((q) => {
      const o = Object.prototype.hasOwnProperty.call(over, q.id) ? over[q.id] : null;
      if (!isObj(o)) return;
      if (typeof o.label === "string" && o.label.trim()) q.text = o.label;
      if (typeof o.priority === "string" && Object.prototype.hasOwnProperty.call(K.priority_rank, o.priority)) {
        q.rank = K.priority_rank[o.priority] + K.label_classes[q.cls].rank;
      }
    });
  };
  C.slideViewport = function (camera, width, height, frame) {
    let vp = H.viewport(width, height, frame.width, frame.height, "cover");
    if (isObj(camera) && "min_zoom" in camera) vp = H.viewportWithFloor(vp, camera.min_zoom);
    return vp;
  };
  C.freeRect = function (boxes, width, height) {
    let top = 0.0, bottom = +height;
    boxes.forEach((b) => {
      if (b[1] + b[3] / 2 < height / 2) { const e = b[1] + b[3]; if (e > top) top = e; }
      else if (b[1] < bottom) bottom = b[1];
    });
    if (bottom < top) bottom = top;
    return [0.0, top, +width, bottom];
  };
  C.usesInset = function (camera) {
    if (!CH.isChoreography(camera)) return false;
    const views = [camera.start].concat((Array.isArray(camera.keyframes) ? camera.keyframes : []).filter(isObj).map((k) => k.to));
    return views.some((v) => isObj(v) && v.inset != null);
  };
  C.cameraSamples = function (camera, vp, n = LB.samples) {
    let raw = parse(camera) || {};
    if (typeof raw !== "object" || Array.isArray(raw)) raw = {};
    const a = H.clampCamera(H.parseCamera(raw.from || raw.to), vp);
    const b = H.clampCamera(H.parseCamera(raw.to || raw.from), vp);
    const out = [];
    for (let k = 0; k < n; k++) {
      const e = k / (n - 1);
      out.push(H.clampCamera({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, zoom: a.zoom + (b.zoom - a.zoom) * e }, vp));
    }
    return out;
  };
  C.plan = function (slide, width, height) {
    const spec = parse(slide.map);
    if (!spec || typeof spec !== "object") return null;
    const frame = C.frame(spec);
    const scene = { places: parse(slide.places) || [], features: parse(slide.features) || [] };
    ["hubs", "links", "network"].forEach((k) => { if (slide[k] != null) scene[k] = parse(slide[k]); });   // Phase 4.2 networks
    const stack = C.layerStack(parse(slide.layers));
    const visible = stack.filter((x) => x.visible).map((x) => x.id);
    let camera = C.activeCamera(slide, width, height);   // Phase 2.4: camera_formats[format] or camera
    const vp = C.slideViewport(camera, width, height, frame);
    let track = null, rest = null, cams, windows = null;
    scene.events = parse(slide.events) || [];
    scene.polities = parse(slide.polities) || [];
    const routes = RT.plan(scene, frame, frame.width, frame.height);   // Phase 2.2: animated routes
    const TR = H.territories;   // Phase 2.3 (history-territories.js): territory states + transitions
    if (!TR && (scene.features || []).some((f) => f && typeof f === "object" && f.polity != null)) throw new Error("Stage.history.territories is not loaded (stage/history-territories.js)");
    const terr = TR && visible.indexOf("territories") >= 0 ? TR.plan(scene, frame, frame.width, frame.height) : null;
    const follow = RT.followSegments(scene, routes);
    const bp = C.battlePlan(slide, frame);   // Phase 3.2: unit movements / phases (null without units or phases)
    const NW = H.network;   // Phase 4.2 (history-network.js): hubs, links, flows; null without a network
    const net = NW ? NW.plan(scene, frame, frame.width, frame.height) : null;
    // fixed boxes (camera-independent; Phase 2.4: computed before the camera so `inset: boxes` views can avoid them)
    const legend = parse(slide.legend) || {};
    const showLegend = visible.indexOf("legend") >= 0 && (legend.show === undefined ? true : legend.show) === true;
    let rows = showLegend ? C.legendItems(scene, visible, !!spec.basemap) : [];
    if (terr && showLegend) rows = TR.legendRows(rows, scene, terr, visible);
    if (showLegend && net !== null) rows = rows.concat(NW.legendRows(scene));
    const portrait = height > width;   // Phase 2.4: vertical layout of the fixed boxes (labels.py PORTRAIT)
    const layout = { portrait, title_lines: null, period_lines: null, legend_cols: 1, legend_col_w: null };
    const lTitle = legend.title != null ? String(legend.title) : "Legend", lPos = legend.position != null ? String(legend.position) : "bottom_right";
    let cbox, lfirst = null;   // lfirst: the default legend layout {cols, w, h, col_w}, placed by C.arrangeBoxes
    const lPosOk = K.legend_positions.indexOf(lPos) >= 0 ? lPos : K.legend_positions[0];
    if (portrait) {
      const lp = showLegend ? C.legendPortrait(rows, lTitle, lPos, width, height) : null;
      if (lp) lfirst = { cols: lp.cols, w: lp.box[2], h: lp.box[3], col_w: lp.col_w };
      const cp = C.cartouchePortrait(String(slide.title || ""), String(slide.period_label || ""), width);
      cbox = cp ? cp.box : null;
      if (cp) { layout.title_lines = cp.title_lines; layout.period_lines = cp.period_lines; }
    } else {
      const lb0 = showLegend ? C.legendBox(rows, lTitle, lPos, width, height) : null;
      if (lb0) lfirst = { cols: 1, w: lb0[2], h: lb0[3], col_w: null };
      cbox = C.cartoucheBox(String(slide.title || ""), String(slide.period_label || ""));
    }
    let chip = terr ? TR.chipBox(terr, cbox) : null;
    if (chip && portrait && !cbox) chip = [chip[0], LB.portrait.top, chip[2], chip[3]];
    let pbox = null;
    if (bp) {   // Phase 3.2: the phase indicator
      pbox = H.units.battle.phaseBox(bp.phases, width);
      if (pbox && portrait) {   // under the cartouche / date chip, left-aligned, at most the frame's inner width
        const P = LB.portrait;
        let below = P.top - P.gap;
        [cbox, chip].forEach((b) => { if (b && b[1] + b[3] > below) below = b[1] + b[3]; });
        const pw = pbox[2] < width - 2 * P.side ? pbox[2] : width - 2 * P.side;
        pbox = [P.side, below + P.gap, pw, pbox[3]];
      }
    }
    // legend + sides key around the top boxes (polish round: collision-aware, camera-independent — layout.py)
    const ar = C.arrangeBoxes(width, height, [cbox, chip, pbox].filter(Boolean),
      lfirst ? { position: lPosOk, variants: C.legendVariants(rows, lTitle, lfirst, width, height) } : null,
      C.unitsKeySize(slide, bp, frame.width / frame.height));
    const lbox = ar.legend, kb = ar.key;
    if (lbox) { layout.legend_cols = ar.cols; layout.legend_col_w = ar.col_w; }
    let free = null;
    if (C.usesInset(camera)) {   // Phase 2.4: the free band between the fixed boxes (incl. the sides key)
      free = C.freeRect([cbox, chip, pbox, lbox, kb].filter(Boolean), width, height);
    }
    if (follow.length && !CH.isChoreography(camera)) camera = C.legacyAsChoreography(camera);
    if (CH.isChoreography(camera)) {   // Phase 2.2: keyframes (+ follow segments); labels checked along the whole path
      const hk = C.battleHooks(bp);
      track = CH.buildTrack(camera, scene, frame, vp, follow, hk.posAt, hk.extraWindows, free);
      const smp = CH.samples(track, vp);
      cams = smp.map((r) => r[0]);
      rest = smp.map((r) => r[1]);
      windows = CH.sampleWindows(track, vp);
    } else {
      cams = C.cameraSamples(camera, vp);
    }
    const syms = C.symbolItems(scene, frame, visible);
    syms.forEach((s) => { s.pts = cams.map((c) => H.toViewport(s.u, s.v, c, vp)); });
    const obstacles = C.symbolBoxes(syms);
    if (cbox) obstacles.push(cams.map(() => cbox));
    if (lbox) obstacles.push(cams.map(() => lbox));
    if (chip) obstacles.push(cams.map(() => chip));
    if (kb) obstacles.push(cams.map(() => kb));   // the sides key hides what is under it like the legend does
    if (bp) {   // Phase 3.2: the phase indicator and the unit tokens (where they rest) are fixed obstacles
      if (pbox) obstacles.push(cams.map(() => pbox));
      C.unitObstacles(slide, frame, bp, cams, vp, windows).forEach((o) => obstacles.push(o));
    }
    let reqs = C.labelRequests(scene, frame, visible);
    if (terr) {   // one label per polity instead of per state
      const sids = {};
      terr.states.forEach((x) => { sids[x.id] = true; });
      reqs = reqs.filter((q) => !sids[q.id]).concat(TR.labelRequests(terr, scene, frame, frame.width, frame.height, visible));
    }
    reqs = reqs.concat(NW ? NW.labelRequests(net, visible) : []);   // Phase 4.2: link labels
    C.applyLabelFormats(reqs, slide, width, height);   // Phase 2.4 (HSD 1.11): per-format label text / priority
    reqs.forEach((q) => { q.pts = cams.map((c) => H.toViewport(q.u, q.v, c, vp)); });
    if (net !== null) {   // Phase 4.2: hub rings are obstacles; a hub site's label sits outside its ring
      NW.ringBoxes(net, cams, vp).forEach((b) => obstacles.push(b));
      NW.widenHubLabels(reqs, net);
    }
    const placed = C.place(reqs, width, height, obstacles, rest);
    let eng = null;
    if (bp && bp.engagements.some((e) => e.label)) {   // Phase 2.4: engagement labels avoid unit tokens
      eng = C.engageOffsets(slide, frame, bp, track, vp, placed, reqs, [cbox, lbox, chip, pbox, kb].filter(Boolean), width, height);
    }
    return { frame: frame.describe(), stack, cameras: cams, symbols: syms, labels: placed,
      legend: { rows, box: lbox }, cartouche: cbox, track, rest, routes, territories: terr, chip, battle: bp, phase_box: pbox, units_key: kb, network: net,
      engage_labels: eng, layout, free, _frame: frame, _vp: vp, _requests: reqs };
  };
  /* Phase 2.4 (map_plan.py engage_label_offsets): engagement id → [offset along the arrow's normal, horizontal shift] —
     the first slot whose label box overlaps no unit token / map label / fixed box / earlier engagement label and stays
     inside the safe frame at every sampled moment it shows; else the slot with the fewest hits (ties: the earlier) */
  C.cameraFn = function (slide, track, vp) {
    if (track) return (t) => CH.cameraAt(t, track, vp);
    let raw = C.activeCamera(slide, vp.w, vp.h) || {};
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) raw = {};
    const move = { from: H.parseCamera(raw.from || raw.to), to: H.parseCamera(raw.to || raw.from), at_s: +raw.at_s || 0,
      duration_s: +raw.duration_s || 0, ease: raw.ease || HC.default_ease };
    return (t) => H.cameraAt(t, move, vp);
  };
  C.engageOffsets = function (slide, frame, bp, track, vp, placed, reqs, fixed, width, height) {
    const BB = H.units.battle, EL = HC.units.battle.engage_label, FADE = HC.units.battle.engage_fade_s;
    const camAt = C.cameraFn(slide, track, vp), aspect = bp.aspect;
    const items = {};
    H.units.plan(slide, frame.width / frame.height).forEach((it) => { items[it.id] = it; });
    const toks = [];
    bp.order.forEach((uid) => {
      const it = items[uid], tr = bp.units[uid];
      const box = it ? BB.tokenBox(it, tr.versions, tr.states.length > 0) : null;
      if (box) toks.push([uid, box]);
    });
    const req = {};
    reqs.forEach((q) => { req[q.id] = q; });
    const labs = placed.filter((x) => x.placed).map((x) => [req[x.id], x]);
    const done = [], out = {};
    const geom = (e, t, cam) => {
      const r = BB.engageAt(e, t);
      if (!(r.o * r.p > 0)) return null;
      const a = BB.unitAt(bp.units[e.a], t, aspect), b = BB.unitAt(bp.units[e.b], t, aspect);
      const [ax, ay] = H.toViewport(a.u, a.v, cam, vp), [bx, by] = H.toViewport(b.u, b.v, cam, vp);
      const dx = bx - ax, dy = by - ay, ln = Math.sqrt(dx * dx + dy * dy);
      const ux = ln > 0 ? dx / ln : 1.0, uy = ln > 0 ? dy / ln : 0.0;
      let sx, sy, ex, ey;
      if (ln - EL.start_px - EL.end_px > 0) {
        sx = ax + ux * EL.start_px; sy = ay + uy * EL.start_px; ex = bx - ux * EL.end_px; ey = by - uy * EL.end_px;
      } else {
        sx = (ax + bx) / 2; sy = (ay + by) / 2; ex = sx; ey = sy;
      }
      return [(sx + ex) / 2, (sy + ey) / 2, ux, uy];
    };
    const boxAt = (g, sl, w) => {
      const h = EL.size * LB.line_height + 2 * EL.pad;
      return [g[0] - g[3] * sl[0] + sl[1] - w / 2, g[1] + g[2] * sl[0] - h / 2, w, h];
    };
    bp.engagements.forEach((e) => {
      if (!e.label) return;
      const text = String(e.label) + (e.uncertain ? " (?)" : "");
      const w = C.textWidth(text, EL.size, 600) + 2 * EL.pad;
      const tEnd = e.t1 + FADE;
      const frames = [];
      for (let k = 0; k < EL.samples; k++) {
        const t = e.t0 + (tEnd - e.t0) * k / (EL.samples - 1);
        const cam = camAt(t);
        const g = geom(e, t, cam);
        if (!g) continue;
        const obs = fixed.slice();
        toks.forEach(([uid, tb]) => {
          const st = BB.unitAt(bp.units[uid], t, aspect);
          const [x, y] = H.toViewport(st.u, st.v, cam, vp);
          obs.push([x + tb[0], y + tb[1], tb[2], tb[3]]);
        });
        labs.forEach(([q, pl]) => { const [x, y] = H.toViewport(q.u, q.v, cam, vp); obs.push([x + pl.dx, y + pl.dy, pl.w, pl.h]); });
        done.forEach(([pe, poff, pw]) => { const pg = geom(pe, t, cam); if (pg) obs.push(boxAt(pg, poff, pw)); });
        frames.push([g, obs]);
      }
      let best = [EL.offsets[0], 0.0], bestN = null;
      outer: for (const off of EL.offsets) {
        for (const sh of EL.shifts) {
          const sl = [off, sh * w];
          let n = 0;
          frames.forEach(([g, obs]) => {
            const bx = boxAt(g, sl, w);
            if (bx[0] < LB.margin || bx[1] < LB.margin || bx[0] + bx[2] > width - LB.margin || bx[1] + bx[3] > height - LB.margin) n += 1;
            obs.forEach((o) => { if (hit(bx, o)) n += 1; });
          });
          if (bestN === null || n < bestN) { best = sl; bestN = n; }
          if (n === 0) break outer;
        }
      }
      out[e.id] = best;
      done.push([e, best, w]);
    });
    return out;
  };
  /* Phase 3.2 (map_plan.py battle_plan / battle_hooks / unit_obstacles): the battle timeline lives in
     Stage.history.units.battle (history-units.js, loaded after this file; called at plan time only) */
  C.battlePlan = function (slide, frame) {
    const units = parse(slide.units), phases = parse(slide.phases);
    if (!(Array.isArray(units) && units.length) && !(Array.isArray(phases) && phases.length)) return null;
    if (!H.units || !H.units.battle) throw new Error("Stage.history.units is not loaded (history-units.js): units / phases need it");
    const scene = {};
    ["units", "sides", "events", "phases", "unit_pack"].forEach((k) => { const v = parse(slide[k]); scene[k] = v === undefined ? null : v; });
    return H.units.battle.plan(scene, frame.width / frame.height);
  };
  C.battleHooks = function (bp) {
    if (!bp) return { posAt: null, extraWindows: null };
    const ew = {};
    bp.phases.forEach((p) => { ew[p.id] = [p.t0, p.t1]; });
    return { posAt: bp.order.length ? ((t) => H.units.battle.positionsAt(bp, t)) : null, extraWindows: ew };
  };
  /* windows (render-coverage round): a unit with a `place` event is no obstacle at a sample whose whole span ends
     before that event starts (map_plan.py unit_obstacles) */
  const OFF_BOX = [-1e9, -1e9, 0.0, 0.0];
  C.unitObstacles = function (slide, frame, bp, cams, vp, windows) {
    const UJ = H.units, out = [];
    const items = {};
    UJ.plan(slide, frame.width / frame.height).forEach((it) => { items[it.id] = it; });
    const placeAt = {};
    const evs = parse(slide.events);
    (Array.isArray(evs) ? evs : []).forEach((ev) => {
      if (ev && typeof ev === "object" && ev.action === "place" && typeof ev.target === "string" && !Object.prototype.hasOwnProperty.call(placeAt, ev.target)) placeAt[ev.target] = CH.eventStart(ev);
    });
    bp.order.forEach((id) => {
      const it = items[id], tr = bp.units[id];
      if (!it) return;
      const box = UJ.battle.tokenBox(it, tr.versions, tr.states.length > 0);
      if (!box) return;
      const on = Object.prototype.hasOwnProperty.call(placeAt, id) ? placeAt[id] : 0.0;
      [tr.rest0].concat(tr.moves.map((m) => m.to)).forEach((r) => {
        out.push(cams.map((c, k) => {
          if (windows && windows[k][1] <= on) return OFF_BOX;
          const xy = H.toViewport(r.u, r.v, c, vp); return [xy[0] + box[0], xy[1] + box[1], box[2], box[3]];
        }));
      });
    });
    return out;
  };
  /* layout.py units_key_size: the sides key's size [w, h] as template.js buildUnits draws it (null without sides +
     units); bundled-font metrics, the template's paddings (K.label.key) */
  const KEY = LB.key;
  C.unitsKeySize = function (slide, bp, aspect) {
    const UJ = H.units;
    const sides = (parse(slide.sides) || []).filter(isObj);
    const units = parse(slide.units);
    if (!sides.length || !(Array.isArray(units) && units.length) || !UJ) return null;
    const items = UJ.plan(slide, aspect);
    const note = items.some((x) => x.placement === "schematic") ? "Unit positions schematic" : null;
    let w = 0.0;
    let bh = KEY.pad * 2 + (note ? KEY.note : 0.0);
    const vLines = (v) => [v.strength, v.casualties ? "losses: " + v.casualties : null].filter(Boolean);
    sides.forEach((x) => {
      const t = String(x.label || x.id);
      const st = isObj(x.strength) ? UJ.strengthLabel(x.strength) : null;
      const vs = bp && (bp.sides[x.id] || []).length > 1 ? bp.sides[x.id] : null;
      const tw = C.textWidth(t, KEY.ts, 400); if (tw > w) w = tw;
      let nSub = 0;
      if (vs) {
        vs.forEach((v) => vLines(v).forEach((ln) => { const sx = C.textWidth(ln, KEY.ss, 400); if (sx > w) w = sx; }));
        nSub = Math.max(...vs.map((v) => vLines(v).length));
      } else if (st) { const sx = C.textWidth(st, KEY.ss, 400); if (sx > w) w = sx; nSub = 1; }
      bh = bh + KEY.row + KEY.sub * nSub;
    });
    if (note) { const tw = C.textWidth(note, KEY.ss, 400); if (tw > w + KEY.sw + 10) w = tw - KEY.sw - 10; }
    return [KEY.pad * 2 + KEY.sw + 10 + w, bh];
  };
  /* the sides key box of a plan (layout.py units_key_box) */
  C.unitsKeyBox = (plan) => (plan && plan.units_key ? plan.units_key : null);

  /* Collision-aware placement of the legend and the sides key around the top boxes (cartouche, date chip, phase card):
     twin of layout.py arrange_boxes / place_key / legend_at and labels.py legend_variants — see the comment there.
     Camera-independent: placed once per slide and format, so nothing moves between frames. */
  const ovArea = (a, b) => {
    const dx = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]);
    const dy = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]);
    return dx > 0 && dy > 0 ? dx * dy : 0.0;
  };
  const boxHit = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
  const outside = (b, width, height) => {
    const m = LB.margin;
    return Math.max(0.0, m - b[0]) + Math.max(0.0, m - b[1]) + Math.max(0.0, b[0] + b[2] - (width - m)) +
      Math.max(0.0, b[1] + b[3] - (height - m));
  };
  const clampV = (v, lo, hi) => (v < lo || hi < lo ? lo : v > hi ? hi : v);
  const under = (box, obst) => {
    let [x, y, w, h] = box;
    for (let i = 0; i < obst.length + 1; i++) {
      let low = null;
      obst.forEach((b) => { if (boxHit([x, y, w, h], b)) { const e = b[1] + b[3]; low = low === null || e > low ? e : low; } });
      if (low === null) break;
      y = low + KEY.gap;
    }
    return [x, y, w, h];
  };
  C.legendVariants = function (rows, title, first, width, height) {
    const L = LB.legend, P = LB.portrait;
    const out = [Object.assign({}, first)];
    if (first.cols !== 1 || rows.length < 2) return out;
    let tw = 0.0;
    rows.forEach((r) => { const x = C.textWidth(r.text, L.text_size, 400); tw = x > tw ? x : tw; });
    const th = title ? C.textWidth(title, L.title_size, 600, 0.08) : 0.0;
    const head = title ? L.title_size * 1.6 : 0.0;
    const col = L.swatch + 12 + tw;
    let w = L.pad * 2 + 2 * col + P.legend_col_gap;
    const h = L.pad * 2 + Math.floor((rows.length + 1) / 2) * L.row + head;
    if (th + L.pad * 2 > w) w = th + L.pad * 2;
    const side = height > width ? P.side : L.margin;
    if (w <= width - 2 * side) out.push({ cols: 2, w, h, col_w: col });
    return out;
  };
  C.legendAt = function (w, h, position, width, height) {
    let x, y;
    if (height > width) {
      const P = LB.portrait;
      x = /right$/.test(position) ? width - P.side - w : P.side;
      y = /^bottom/.test(position) ? height - P.bottom - h : P.top;
    } else {
      const L = LB.legend;
      x = /right$/.test(position) ? width - L.margin - w : L.margin;
      y = /^bottom/.test(position) ? height - L.margin - h : L.margin;
    }
    return [x, y, w, h];
  };
  C.placeKey = function (size, lb, tops, width, height) {
    const [bw, bh] = size;
    const portrait = height > width, g = KEY.gap, m = LB.margin, P = LB.portrait;
    const obst = tops.concat(lb ? [lb] : []);
    const cands = [];   // [x, y, top-anchored]
    if (lb) {
      const right = lb[0] + lb[2] / 2 > width / 2;
      const low = lb[1] + lb[3] / 2 > height / 2;
      const xa = right ? lb[0] + lb[2] - bw : lb[0];
      cands.push([xa, low ? lb[1] - bh - g : lb[1] + lb[3] + g, false]);
      cands.push([right ? lb[0] - g - bw : lb[0] + lb[2] + g, low ? lb[1] + lb[3] - bh : lb[1], false]);
    }
    const side = portrait ? P.side : 64.0;
    const yb = height - (portrait ? P.bottom : 64.0) - bh;
    const yt = portrait ? P.top : 64.0;
    const xr = width - side - bw;
    cands.push([side, yb, false], [xr, yb, false], [xr, yt, true], [side, yt, true]);
    let best = null;
    for (const [cx, cy, top] of cands) {
      const x = clampV(cx, m, width - m - bw);
      let box = [x, cy, bw, bh];
      if (top) box = under(box, obst);
      box = [x, clampV(box[1], m, height - m - bh), bw, bh];
      let cost = 0.0;
      obst.forEach((b) => { cost = cost + ovArea(box, b); });
      if (cost === 0) return [box, 0.0];
      if (best === null || cost < best[0]) best = [cost, box];
    }
    return [best[1], best[0]];
  };
  C.arrangeBoxes = function (width, height, tops, legend, keySize) {
    if (!legend || !legend.variants || !legend.variants.length) {
      if (!keySize) return { legend: null, cols: 1, col_w: null, key: null, cost: 0.0 };
      const [kb, kc] = C.placeKey(keySize, null, tops, width, height);
      return { legend: null, cols: 1, col_w: null, key: kb, cost: kc };
    }
    const pos = String(legend.position), us = pos.indexOf("_");
    const vert = (pos.startsWith("bottom") ? "top" : "bottom") + pos.slice(us);
    const horiz = pos.slice(0, us) + (pos.endsWith("right") ? "_left" : "_right");
    const diag = vert.slice(0, vert.indexOf("_")) + horiz.slice(horiz.indexOf("_"));
    let best = null;
    for (const p of [pos, vert, horiz, diag]) {
      for (const v of legend.variants) {
        let lb = C.legendAt(v.w, v.h, p, width, height);
        if (p.startsWith("top")) lb = under(lb, tops);
        let cost = outside(lb, width, height) * 1000.0;
        tops.forEach((b) => { cost = cost + ovArea(lb, b); });
        let kb = null;
        if (keySize) { const r = C.placeKey(keySize, lb, tops, width, height); kb = r[0]; cost = cost + r[1]; }
        const out = { legend: lb, cols: v.cols, col_w: v.col_w, key: kb, cost };
        if (cost === 0) return out;
        if (best === null || cost < best[0]) best = [cost, out];
      }
    }
    return best[1];
  };

  /* ------------------------------------------------------------------ basemaps (generated history-geodata.js) */
  let geoPromise = null;
  C.loadGeodata = function () {
    if (root.HISTORY_GEODATA) return Promise.resolve(root.HISTORY_GEODATA);
    if (geoPromise) return geoPromise;
    geoPromise = new Promise((resolve, reject) => {
      if (typeof document === "undefined") { reject(new Error("HISTORY_GEODATA is not loaded")); return; }
      const sc = document.createElement("script");
      sc.src = stageBase + "history-geodata.js?v=" + encodeURIComponent(HC.engine_version);
      sc.onload = () => (root.HISTORY_GEODATA ? resolve(root.HISTORY_GEODATA) : reject(new Error("history-geodata.js defined no data")));
      sc.onerror = () => { geoPromise = null; reject(new Error("history-geodata.js could not be loaded")); };
      document.head.appendChild(sc);
    });
    return geoPromise;
  };
  /* exact lookup: {features, sha256} or {error}; never substituted */
  C.basemap = function (data, id) {
    const reg = H.asset(String(id || ""));
    if (reg.error) return { error: reg.error };
    if (reg.asset.kind !== "map_base" || reg.asset.format !== "geojson") return { error: `asset '${id}' is not a geojson map_base` };
    const g = data && Object.prototype.hasOwnProperty.call(data, id) ? data[id] : null;
    if (!g) return { error: `basemap '${id}' is missing from history-geodata.js (run: python3 -m khordegir index)` };
    if (g.sha256 !== reg.asset.sha256) return { error: `basemap '${id}' in history-geodata.js does not match the registry sha256` };
    return { features: g.features, sha256: g.sha256 };
  };
})();
