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
    if (uncertain) rows.push({ key: "uncertain", layer: "legend", text: K.legend_text.uncertain });
    return rows;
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
  CH.resolveView = function (view, prev, pos, vp) {
    const v = isObj(view) ? view : {};
    let x = prev.x, y = prev.y, z = prev.zoom;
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
  CH.buildTrack = function (camera, scene, frame, vp, follow) {
    const cam = isObj(camera) ? camera : {};
    const pos = CH.itemPositions(scene, frame);
    const windows = CH.eventWindows(scene.events);
    const start = CH.resolveView(cam.start, H.clampCamera({ x: 0.5, y: 0.5, zoom: 1.0 }, vp), pos, vp);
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
      if (seg.kind === "move") { seg.to = CH.resolveView(seg._to, prev, pos, vp); delete seg._to; prev = seg.to; }
      else prev = seg.end_view;
      segs.push(seg);
    });
    return { start, segs };
  };
  CH.cameraAt = function (t, track, vp, followAt) {
    let cam = track.start;
    for (const seg of track.segs) {
      if (t < seg.t0) break;
      if (t >= seg.t1) { cam = seg.kind === "move" ? seg.to : seg.end_view; continue; }
      if (seg.kind === "move") return CH.interp(seg.from, seg.to, H.ease(seg.ease, (t - seg.t0) / (seg.t1 - seg.t0)), vp);
      return followAt(t, seg, vp);
    }
    return cam;
  };
  function sampleZoom(za, zb, e) {
    const zm = Math.sqrt(za * zb);
    if (e === 0.5) return zm;
    if (e === 0.25) return Math.sqrt(za * zm);
    return Math.sqrt(zm * zb);
  }
  CH.samples = function (track, vp, followSamples) {
    const out = [[track.start, true]];
    track.segs.forEach((seg) => {
      if (seg.kind === "move") {
        const a = seg.from, b = seg.to;
        CHO.sample_eases.forEach((e) => {
          out.push([H.clampCamera({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, zoom: sampleZoom(a.zoom, b.zoom, e) }, vp), false]);
        });
        out.push([b, true]);
      } else if (followSamples) followSamples(seg, vp).forEach((r) => out.push(r));
    });
    return out;
  };
  CH.trackEnd = (track) => track.segs.reduce((m, s) => (s.t1 > m ? s.t1 : m), 0.0);

  /* ------------------------------------------------------------------ the whole plan (map_plan.py) */
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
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
    const stack = C.layerStack(parse(slide.layers));
    const visible = stack.filter((x) => x.visible).map((x) => x.id);
    const vp = H.viewport(width, height, frame.width, frame.height, "cover");
    const camera = parse(slide.camera);
    let track = null, rest = null, cams;
    if (CH.isChoreography(camera)) {   // Phase 2.2: keyframes (+ follow segments); labels checked along the whole path
      scene.events = parse(slide.events) || [];
      track = CH.buildTrack(camera, scene, frame, vp);
      const smp = CH.samples(track, vp);
      cams = smp.map((r) => r[0]);
      rest = smp.map((r) => r[1]);
    } else {
      cams = C.cameraSamples(slide.camera, vp);
    }
    const syms = C.symbolItems(scene, frame, visible);
    syms.forEach((s) => { s.pts = cams.map((c) => H.toViewport(s.u, s.v, c, vp)); });
    const legend = parse(slide.legend) || {};
    const showLegend = visible.indexOf("legend") >= 0 && (legend.show === undefined ? true : legend.show) === true;
    const rows = showLegend ? C.legendItems(scene, visible, !!spec.basemap) : [];
    const lbox = showLegend ? C.legendBox(rows, legend.title != null ? String(legend.title) : "Legend",
      legend.position != null ? String(legend.position) : "bottom_right", width, height) : null;
    const cbox = C.cartoucheBox(String(slide.title || ""), String(slide.period_label || ""));
    const obstacles = C.symbolBoxes(syms);
    if (cbox) obstacles.push(cams.map(() => cbox));
    if (lbox) obstacles.push(cams.map(() => lbox));
    const reqs = C.labelRequests(scene, frame, visible);
    reqs.forEach((q) => { q.pts = cams.map((c) => H.toViewport(q.u, q.v, c, vp)); });
    const placed = C.place(reqs, width, height, obstacles, rest);
    return { frame: frame.describe(), stack, cameras: cams, symbols: syms, labels: placed,
      legend: { rows, box: lbox }, cartouche: cbox, track, rest, _frame: frame, _vp: vp, _requests: reqs };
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
