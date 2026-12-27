/* history_map — the historical documentary map scene (Phase 1.3 foundation; schema.json "history_scene": true).
   Draws: the registry base map (map_asset id → Stage.history.asset), one marker + label per place from the data,
   and one deterministic camera move. Everything is a pure function of the slide and the seek time:
   positions come from Stage.history (normalised map_viewbox → viewport), easing from contract tokens,
   randomness from Stage.history.rng (Stage.fx.rngFor). No clock, no Math.random.
   Phase 2 grows this template (routes, territories, layers) instead of adding a template per mode.

   Two modes (SCENE-DATA-CONTRACT §11.9):
   - image mode (`map_asset`): the Phase 1.3 drawing below, unchanged (the smoke example renders byte-identically);
   - map mode (`map:` frame, Phase 2.1): every layer drawn from data by buildMapMode() — projection, layer stack,
     atlas-token styles, symbols, collision-free labels and legend all come from Stage.history.carto, the twin of
     khordegir/history/{projection,cartography,labels,map_plan}.py. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const svgEl = (tag, attrs, parent) => {
    const e = document.createElementNS(NS, tag);
    if (attrs) Object.keys(attrs).forEach((k) => e.setAttribute(k, attrs[k]));
    if (parent) parent.appendChild(e);
    return e;
  };
  const f2 = (x) => x.toFixed(2);

  /* map pixel path of one geometry part list: lines open, rings closed (Z) */
  function pathD(parts, toPx) {
    let d = "";
    parts.forEach(([what, pts]) => {
      if (!pts || pts.length < 2) return;
      pts.forEach((q, i) => { const p = toPx(q); d += (i === 0 ? "M" : "L") + f2(p[0]) + " " + f2(p[1]); });
      if (what === "ring") d += "Z";
    });
    return d;
  }
  function parts(g) {
    const c = g.coordinates;
    switch (g.type) {
      case "line": return [["line", c]];
      case "multiline": return c.map((l) => ["line", l]);
      case "polygon": return c.map((r) => ["ring", r]);
      case "multipolygon": { const out = []; c.forEach((poly) => poly.forEach((r) => out.push(["ring", r]))); return out; }
      default: return [];
    }
  }

  function buildMapMode(s, A, fail) {
    const H = Stage.history, Cc = H.carto, K = H.contract.carto;
    const W = A.W, Hh = A.H;
    const col = (tok) => H.color(tok);
    const FONT = '"Inter", "Vazirmatn", sans-serif';
    const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
    if (!Cc) { fail("Stage.history.carto is not loaded (stage/history-carto.js)"); return; }
    let plan;
    try { plan = Cc.plan(s, W, Hh); } catch (e) { fail(String(e && e.message || e)); return; }
    if (!plan) { fail("map must be a mapping {projection, bounds}"); return; }
    const frame = plan._frame, vp = plan._vp;
    const mapW = frame.width, mapH = frame.height;
    const spec = parse(s.map);
    const camRaw = parse(s.camera) || {};
    const move = {
      from: H.parseCamera(camRaw.from || camRaw.to), to: H.parseCamera(camRaw.to || camRaw.from),
      at_s: +camRaw.at_s || 0, duration_s: +camRaw.duration_s || 0, ease: camRaw.ease || H.contract.default_ease,
    };
    H.ease(move.ease, 0);
    const stack = plan.stack.filter((l) => l.visible);
    const visible = stack.map((l) => l.id);
    const scene = { places: parse(s.places) || [], features: parse(s.features) || [] };
    const items = Cc.mapItems(scene);
    const uncertain = (it) => K.uncertain.indexOf(it.certainty) >= 0;
    const toPxFn = (space) => {
      const f = space === "normalized" ? ((x, y) => [+x, +y]) : frame.toUnit;
      return (q) => { const uv = f(q[0], q[1]); return [uv[0] * mapW, uv[1] * mapH]; };
    };

    const box = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden",
      background: visible.indexOf("water") >= 0 ? col(K.layer_styles.water.fill) : col("atlasPaper") });
    const svg = svgEl("svg", { width: W, height: Hh, viewBox: `0 0 ${W} ${Hh}` });
    Object.assign(svg.style, { position: "absolute", left: "0px", top: "0px", overflow: "hidden" });
    box.appendChild(svg);
    const defs = svgEl("defs", null, svg);
    // patterns in map space (terrain hatching, desert stipple, forest dots): fixed geometry, no randomness
    const hatch = svgEl("pattern", { id: "hm-hatch", patternUnits: "userSpaceOnUse", width: 9, height: 9, patternTransform: "rotate(35)" }, defs);
    svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 9, stroke: col(K.layer_styles.terrain.hatch), "stroke-width": 1.6 }, hatch);
    const stip = svgEl("pattern", { id: "hm-stipple", patternUnits: "userSpaceOnUse", width: 14, height: 14 }, defs);
    [[3, 4, 1.3], [10, 2, 1.0], [7, 10, 1.4], [12, 12, 0.9], [1, 12, 1.0]].forEach(([x, y, r]) =>
      svgEl("circle", { cx: x, cy: y, r, fill: col(K.layer_styles.desert.stipple) }, stip));
    const dots = svgEl("pattern", { id: "hm-forest", patternUnits: "userSpaceOnUse", width: 12, height: 12 }, defs);
    [[3, 3], [9, 9]].forEach(([x, y]) => svgEl("circle", { cx: x, cy: y, r: 2.4, fill: col(K.layer_styles.forest.dots) }, dots));

    const mapGroups = [];      // map-space groups (camera matrix)
    const strokeGroups = [];   // {g, width, dash}: screen-pixel stroke widths / dashes, rescaled every frame
    const layerG = {};
    // Phase 2.2: with animated routes, the layers from the first animated route's layer up are drawn in a second <svg>
    // on its own compositing layer. The base map then never re-rasterises because a route grew (only when the camera
    // moves, and then whole), so a frame does not depend on which frames were rendered before it (Chromium rasterises
    // a partly invalidated base map with history-dependent antialiasing). Scenes without animated routes: one <svg>.
    const routeLayers = (plan.routes || []).map((r) => K.kinds[r.kind].layer);
    const firstDyn = stack.findIndex((l) => routeLayers.indexOf(l.id) >= 0);
    let svgTop = null;
    if (firstDyn >= 0) {
      svgTop = svgEl("svg", { width: W, height: Hh, viewBox: `0 0 ${W} ${Hh}`, "data-svg": "routes" });
      Object.assign(svgTop.style, { position: "absolute", left: "0px", top: "0px", overflow: "hidden", willChange: "transform" });
      svg.style.willChange = "transform";
      box.appendChild(svgTop);
      svgTop = svgEl("g", { "data-frame-wrap": "1" }, svgTop); // re-transformed every frame: see apply()
    }
    stack.forEach((l, i) => {
      const g = svgEl("g", { "data-layer": l.id, opacity: l.opacity }, firstDyn >= 0 && i >= firstDyn ? svgTop : svg);
      layerG[l.id] = g;
    });
    const mapSpace = (lid) => {
      const g = svgEl("g", { "data-space": "map" }, layerG[lid]);
      mapGroups.push(g);
      return g;
    };
    const styled = (parent, st) => {
      const g = svgEl("g", {}, parent);
      g.setAttribute("fill", st.fill ? col(st.fill) : "none");
      if (st.fill_opacity != null) g.setAttribute("fill-opacity", st.fill_opacity);
      g.setAttribute("stroke", st.stroke ? col(st.stroke) : "none");
      g.setAttribute("stroke-linejoin", "round");
      g.setAttribute("stroke-linecap", "round");
      if (st.opacity != null) g.setAttribute("opacity", st.opacity);
      if (st.stroke && st.width) strokeGroups.push({ g, width: +st.width, dash: st.dash || null });
      return g;
    };
    // effective style of an item: layer style < kind style < feature style; uncertain → dashed + lighter fill
    const styleOf = (it, lid) => {
      const st = Object.assign({}, K.layer_styles[lid] || {}, K.kind_styles[it.kind] || {});
      const fs = it.style && typeof it.style === "object" ? it.style : {};
      if (fs.color) { if (st.fill && lid === "territories") st.fill = fs.color; st.stroke = fs.color; }
      if (fs.width) st.width = +fs.width;
      if (fs.line === "dashed") st.dash = [10, 6];
      else if (fs.line === "dotted") st.dash = [2, 5];
      else if (fs.line === "solid") st.dash = null;
      if (K.kinds[it.kind] && K.kinds[it.kind].historical && uncertain(it)) {
        st.dash = K.uncertain_dash;
        if (st.fill_opacity != null) st.fill_opacity = st.fill_opacity * K.uncertain_fill_factor;
      }
      return st;
    };
    const groupCache = {};
    const groupFor = (lid, st) => {
      const key = lid + "|" + JSON.stringify([st.fill, st.fill_opacity, st.stroke, st.width, st.dash, st.opacity]);
      if (!groupCache[key]) groupCache[key] = styled(mapSpace(lid), st);
      return groupCache[key];
    };

    /* basemap (registry geojson, loaded on demand; core waits for it before the first frame) */
    const vectorLayers = ["water", "land", "terrain", "desert", "forest", "lakes", "rivers", "coastline", "graticule",
      "territories", "borders_modern", "borders_historical", "roads", "routes"];
    if (layerG.water) {
      const g = groupFor("water", { fill: K.layer_styles.water.fill });
      svgEl("rect", { x: 0, y: 0, width: f2(mapW), height: f2(mapH) }, g);
    }
    const landClip = svgEl("clipPath", { id: "hm-land", clipPathUnits: "userSpaceOnUse" }, defs);
    const drawBasemap = (feats) => {
      const byLayer = { land: "land", coastline: "coastline", river: "rivers", lake: "lakes" };
      const toPx = toPxFn("lonlat");
      let landD = "";
      feats.forEach((ft) => {
        const lid = byLayer[ft.kind];
        const d = pathD(parts(ft.geometry), toPx);
        if (ft.kind === "land") landD += d;
        if (!layerG[lid] || !d) return;
        const st = Object.assign({}, K.layer_styles[lid]);
        svgEl("path", { d, "fill-rule": "evenodd" }, groupFor(lid, st));
      });
      if (landD) svgEl("path", { d: landD, "clip-rule": "evenodd" }, landClip);
    };
    if (spec.basemap) {
      const pr = Cc.loadGeodata().then((data) => {
        const bm = Cc.basemap(data, spec.basemap);
        if (bm.error) { fail(bm.error); return; }
        drawBasemap(bm.features);
      }).catch((e) => fail(String(e && e.message || e)));
      Stage._mediaWait.push(pr);
    }
    // seeded paper grain over the land (map space): the same specks for the same project / slide / seed
    if (layerG.land) {
      const r = H.rng(s, "paper");
      const gg = svgEl("g", { fill: col("atlasInkSoft") }, mapSpace("land"));
      for (let i = 0; i < 140; i++) {
        svgEl("circle", { cx: (r() * mapW).toFixed(2), cy: (r() * mapH).toFixed(2), r: (0.6 + r() * 1.5).toFixed(2),
          opacity: (0.08 + r() * 0.12).toFixed(3) }, gg);
      }
    }
    // graticule
    if (layerG.graticule) {
      const g = groupFor("graticule", K.layer_styles.graticule);
      const toPx = toPxFn("lonlat");
      frame.graticule().forEach((ln) => svgEl("path", { d: pathD([["line", ln]], toPx) }, g));
    }
    // data features (vector layers), data order inside each layer; animated routes (Phase 2.2) are drawn below
    const animated = {};
    (plan.routes || []).forEach((r) => { animated[r.id] = r; });
    items.forEach((it) => {
      const kd = K.kinds[it.kind];
      const lid = kd.layer;
      const g = it.geometry;
      if (!layerG[lid] || vectorLayers.indexOf(lid) < 0 || g.type === "point") return;
      if (Object.prototype.hasOwnProperty.call(animated, String(it.id))) return;
      const st = styleOf(it, lid);
      if (lid === "terrain") { if (g.type === "polygon" || g.type === "multipolygon") st.fill = null; }
      const d = pathD(parts(g), toPxFn(g.space || "lonlat"));
      if (!d) return;
      const grp = groupFor(lid, st);
      const path = svgEl("path", { d, "fill-rule": "evenodd", "data-id": String(it.id) }, grp);
      if (g.type === "polygon" || g.type === "multipolygon") {
        if (lid === "terrain") path.setAttribute("fill", "url(#hm-hatch)");
        if (lid === "desert") path.setAttribute("fill", "url(#hm-stipple)");
        if (lid === "forest") path.setAttribute("fill", "url(#hm-forest)");
        if (lid === "terrain") path.setAttribute("stroke", "none");
      } else {
        path.setAttribute("fill", "none");
      }
      if (lid === "territories" && spec.basemap) path.setAttribute("clip-path", "url(#hm-land)");
    });

    /* animated routes (Phase 2.2, Stage.history.carto.routes = history/routes.py): per certainty run a soft band
       (uncertain runs) + the line drawn up to the head, optional ghost of the whole route, a highlight trail behind
       the head, direction chevrons at fixed arc positions and the head itself. Paths live in map space (camera
       matrix); chevrons and the head in viewport space (constant size). Everything is recomputed from the seek time. */
    const RT = Cc.routes, RD = K.routes.draw;
    const itemById = {};
    items.forEach((it) => { itemById[String(it.id)] = it; });
    const scaled = [];   // {el, width, dash}: screen-px stroke widths / dashes of route paths, rescaled every frame
    const routeViews = (plan.routes || []).map((r) => {
      const it = itemById[r.id];
      const lid = K.kinds[r.kind].layer;
      if (!it || !layerG[lid]) return null;
      const g = mapSpace(lid);
      g.setAttribute("data-route", r.id);
      const base = styleOf(Object.assign({}, it, { certainty: r.certainty }), lid);
      const stroke = col(base.stroke || "atlasInk"), w = +base.width || 4;
      const path = (parent, attrs, width, dash) => {
        const el = svgEl("path", Object.assign({ fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, attrs), parent);
        scaled.push({ el, width, dash: dash || null });
        return el;
      };
      const st = r.win.style;

      // one <line> per route segment (constant geometry once passed; only the segment under the head moves): a path
      // whose `d` grows every frame rasterises with history-dependent antialiasing in Chromium, single lines do not
      const segLines = (parent, j0, j1) => {
        const out = [];
        for (let j = j0; j < j1; j++) {
          if (r.geo.gap[j] || !(r.geo.seg[j] > 0)) continue;
          const p0 = r.geo.pts[j];
          out.push({ j, el: svgEl("line", { x1: f2(p0[0]), y1: f2(p0[1]), x2: f2(p0[0]), y2: f2(p0[1]), visibility: "hidden" }, parent) });
        }
        return out;
      };
      const group = (attrs, width, dash) => {
        const el = svgEl("g", Object.assign({ fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, attrs), g);
        scaled.push({ el, width, dash: dash || null });
        return el;
      };
      let ghost = null;
      if (st.ghost) {   // the whole route, faint and dotted (constant per-segment lines)
        ghost = group({ stroke, "stroke-opacity": 0, "data-part": "ghost" }, w * 0.6, [2, 7]);
        segLines(ghost, 0, r.geo.seg.length).forEach((x) => {
          const p1 = r.geo.pts[x.j + 1];
          x.el.setAttribute("x2", f2(p1[0])); x.el.setAttribute("y2", f2(p1[1])); x.el.setAttribute("visibility", "visible");
        });
      }
      const runs = r.runs.map((run) => {
        const rs = styleOf(Object.assign({}, it, { certainty: run.certainty }), lid);
        const bandG = run.uncertain ? group({ stroke: col("atlasUncertain"), "stroke-opacity": RD.band_opacity, "data-part": "band" }, RD.band_width_px) : null;
        const lineG = group({ stroke: rs.stroke ? col(rs.stroke) : stroke, "data-part": run.uncertain ? "run-uncertain" : "run" }, +rs.width || w, rs.dash);
        return { run, band: bandG ? segLines(bandG, run.a, run.b) : null, line: segLines(lineG, run.a, run.b) };
      });
      const trailG = st.trail_px > 0 ? group({ stroke: col("atlasHighlight"), "data-part": "trail" }, w + 3) : null;
      const trail = trailG ? { g: trailG, lines: segLines(trailG, 0, r.geo.seg.length) } : null;
      const vg = svgEl("g", { "data-route-marks": r.id }, layerG[lid]);
      const chev = st.chevrons ? r.chevrons.map((c) => {
        const o = svgEl("g", { "stroke-opacity": 0 }, vg);
        // two strokes as <line>s (round caps): Chromium caches the raster of small moving <path>s across frames
        [[col("atlasPaperLight"), 7], [stroke, 3.5]].forEach(([c, sw]) => {
          svgEl("line", { x1: -6, y1: -7, x2: 4, y2: 0, stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, o);
          svgEl("line", { x1: -6, y1: 7, x2: 4, y2: 0, stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, o);
        });
        return { c, o };
      }) : [];
      let head = null;
      if (st.head) {
        head = svgEl("g", { opacity: 0, "data-part": "head" }, vg);
        svgEl("circle", { r: 10, fill: col("atlasPaperLight"), stroke, "stroke-width": 4 }, head);
        svgEl("circle", { r: 4, fill: stroke }, head);
      }
      if (r.win.dur > 0) Stage.tl.to({ _route: 0 }, { _route: 1, duration: r.win.dur, ease: "none" }, r.win.t0); // keeps the run inside the clip
      return { r, ghost, runs, trail, chev, head, trailPx: Math.min(+st.trail_px || 0, K.routes.max_trail_px) };
    }).filter(Boolean);
    const routeState = [];
    const drawRoutes = (t, cam, m) => {
      routeState.length = 0;
      routeViews.forEach((v) => {
        const r = v.r, geo = r.geo;
        const started = t >= r.win.t0;
        const p = started ? RT.progress(r.win, t) : 0;
        const a = started ? p * geo.total : -1;
        const fade = t <= r.end ? 1 : Math.max(0, 1 - (t - r.end) / RD.head_fade_s);
        // fades use stroke-opacity on the strokes, never group opacity (a group with opacity < 1 is composited
        // offscreen, and Chromium's raster of it depends on earlier frames)
        if (v.ghost) v.ghost.setAttribute("stroke-opacity", started ? RD.ghost_opacity : 0);
        // segment j shown from its start up to min(its end, hi) and from max(its start, lo)
        const showSeg = (x, lo, hi) => {
          const j = x.j, c0 = geo.cum[j], c1 = geo.cum[j + 1];
          const P = geo.pts, L = geo.seg[j];
          if (!(hi > c0) || !(lo < c1) || !(hi > lo)) {   // hidden, collapsed to its start (no state from earlier seeks)
            x.el.setAttribute("x1", f2(P[j][0])); x.el.setAttribute("y1", f2(P[j][1]));
            x.el.setAttribute("x2", f2(P[j][0])); x.el.setAttribute("y2", f2(P[j][1]));
            x.el.setAttribute("visibility", "hidden");
            return;
          }
          const at = (q) => { const u = (q - c0) / L; return [P[j][0] + (P[j + 1][0] - P[j][0]) * u, P[j][1] + (P[j + 1][1] - P[j][1]) * u]; };
          const p0 = lo > c0 ? at(lo) : P[j], p1 = hi < c1 ? at(hi) : P[j + 1];
          x.el.setAttribute("x1", f2(p0[0])); x.el.setAttribute("y1", f2(p0[1]));
          x.el.setAttribute("x2", f2(p1[0])); x.el.setAttribute("y2", f2(p1[1]));
          x.el.setAttribute("visibility", "visible");
        };
        v.runs.forEach((x) => {
          x.line.forEach((sl) => showSeg(sl, 0, a));
          if (x.band) x.band.forEach((sl) => showSeg(sl, 0, a));
        });
        if (v.trail) {
          const on = a > 0 && fade > 0;
          v.trail.lines.forEach((sl) => showSeg(sl, on ? Math.max(0, a - v.trailPx) : 0, on ? a : -1));
          v.trail.g.setAttribute("stroke-opacity", (RD.trail_opacity * fade).toFixed(4));
        }
        v.chev.forEach((x) => {
          const op = a < x.c[0] ? 0 : Math.min(1, (a - x.c[0]) / RD.chevron_fade_px);
          x.o.setAttribute("stroke-opacity", op.toFixed(4));
          // set every frame, hidden or not: the DOM is a pure function of t (no state left from earlier seeks)
          const xy = H.toViewport(x.c[1] / mapW, x.c[2] / mapH, cam, vp);
          x.o.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])}) rotate(${(Math.atan2(x.c[4], x.c[3]) * 180 / Math.PI).toFixed(2)})`);
        });
        const q = RT.pointAt(geo, a >= 0 ? a : 0);
        const hxy = H.toViewport(q[0] / mapW, q[1] / mapH, cam, vp);
        if (v.head) {
          v.head.setAttribute("opacity", a >= 0 ? fade.toFixed(4) : "0");
          v.head.setAttribute("transform", `translate(${f2(hxy[0])},${f2(hxy[1])})`);
        }
        routeState.push({ id: r.id, p, a, head: a >= 0 ? hxy : null });
      });
      scaled.forEach((sg) => {
        sg.el.setAttribute("stroke-width", (sg.width / m.scale).toFixed(4));
        if (sg.dash) sg.el.setAttribute("stroke-dasharray", sg.dash.map((d) => (d / m.scale).toFixed(4)).join(" "));
      });
    };
    // waypoints and route labels appear when the head passes them (an explicit `place` event still wins)
    const passAt = {};
    (plan.routes || []).forEach((r) => {
      r.waypoints.forEach((wp) => { if (!(wp.id in passAt) || wp.t < passAt[wp.id]) passAt[wp.id] = wp.t; });
      if (r.label && !(r.id in passAt)) passAt[r.id] = r.label.t;
    });

    /* symbols (viewport space; constant size while the camera zooms) */
    const symG = layerG.symbols || layerG.terrain;
    const symbols = plan.symbols.map((sy) => {
      const parent = sy.kind === "mountain" ? layerG.terrain : layerG.symbols;
      if (!parent) return null;
      const outer = svgEl("g", { "data-id": sy.id }, parent);
      const inner = svgEl("g", {}, outer);
      const halo = col("atlasPaperLight"), ink = col("atlasInk"), rust = col("atlasRust");
      const dash = sy.uncertain ? "4 3" : null;
      const fillMain = sy.uncertain ? halo : rust;
      const R = sy.r;
      if (sy.kind === "capital") {
        svgEl("circle", { r: R, fill: halo, stroke: rust, "stroke-width": 4, "stroke-dasharray": dash || "none" }, inner);
        svgEl("circle", { r: R * 0.42, fill: sy.uncertain ? "none" : rust, stroke: sy.uncertain ? rust : "none", "stroke-width": 2 }, inner);
      } else if (sy.kind === "city") {
        svgEl("circle", { r: R - 1, fill: fillMain, stroke: sy.uncertain ? rust : halo, "stroke-width": 3, "stroke-dasharray": dash || "none" }, inner);
      } else if (sy.kind === "port") {
        svgEl("circle", { r: R - 1, fill: sy.uncertain ? halo : col("atlasSea"), stroke: sy.uncertain ? col("atlasSea") : halo, "stroke-width": 3, "stroke-dasharray": dash || "none" }, inner);
      } else if (sy.kind === "fortress") {
        svgEl("rect", { x: -(R - 2), y: -(R - 2), width: 2 * (R - 2), height: 2 * (R - 2), fill: sy.uncertain ? halo : ink, stroke: sy.uncertain ? ink : halo, "stroke-width": 3, "stroke-dasharray": dash || "none" }, inner);
      } else if (sy.kind === "battle") {
        const a = R * 0.75;
        [[-a, -a, a, a], [-a, a, a, -a]].forEach(([x1, y1, x2, y2]) => {
          svgEl("line", { x1, y1, x2, y2, stroke: halo, "stroke-width": 8, "stroke-linecap": "round" }, inner);
        });
        [[-a, -a, a, a], [-a, a, a, -a]].forEach(([x1, y1, x2, y2]) => {
          svgEl("line", { x1, y1, x2, y2, stroke: rust, "stroke-width": 4.5, "stroke-linecap": "round", "stroke-dasharray": dash || "none" }, inner);
        });
      } else if (sy.kind === "mountain") {
        svgEl("path", { d: `M${-R} ${R * 0.7}L0 ${-R * 0.8}L${R} ${R * 0.7}Z`, fill: sy.uncertain ? halo : col("atlasInkSoft"), stroke: halo, "stroke-width": 2.5 }, inner);
      }
      return { sy, outer, inner };
    }).filter(Boolean);
    void symG;

    /* labels (viewport space, placed once by Stage.history.carto.place; dropped labels are never drawn) */
    const reqById = {};
    plan._requests.forEach((q) => { reqById[q.id] = q; });
    const labels = [];
    if (layerG.labels) {
      plan.labels.forEach((pl) => {
        if (!pl.placed) return;
        const q = reqById[pl.id];
        const lc = K.label_classes[q.cls];
        const outer = svgEl("g", { "data-label": pl.id }, layerG.labels);
        const t = svgEl("text", { x: f2(K.label.pad), y: f2(pl.h / 2), "dominant-baseline": "central", "font-family": FONT,
          "font-weight": lc.weight, "font-size": lc.size, "letter-spacing": lc.ls ? (lc.ls * lc.size).toFixed(2) : 0,
          "font-style": lc.italic ? "italic" : "normal", fill: col(lc.color), stroke: col("atlasPaperLight"),
          "stroke-width": 5, "stroke-linejoin": "round", "paint-order": "stroke" }, outer);
        t.textContent = q.text;
        labels.push({ pl, q, outer });
      });
    }

    /* legend (viewport space, box computed by the planner so labels avoid it) */
    let legendG = null;
    if (layerG.legend && plan.legend.box) {
      const [lx, ly, lw, lh] = plan.legend.box;
      const L = K.label.legend;
      const legend = parse(s.legend) || {};
      const title = legend.title != null ? String(legend.title) : "Legend";
      legendG = svgEl("g", { transform: `translate(${f2(lx)},${f2(ly)})` }, layerG.legend);
      svgEl("rect", { x: 0, y: 0, width: f2(lw), height: f2(lh), fill: col(K.layer_styles.legend.fill), stroke: col(K.layer_styles.legend.stroke),
        "stroke-width": K.layer_styles.legend.width }, legendG);
      let y = L.pad;
      if (title) {
        const tt = svgEl("text", { x: L.pad, y: f2(y + L.title_size * 0.8), "font-family": FONT, "font-weight": 600, "font-size": L.title_size,
          "letter-spacing": (0.08 * L.title_size).toFixed(2), fill: col(K.layer_styles.legend.color) }, legendG);
        tt.textContent = title;
        y += L.title_size * 1.6;
      }
      plan.legend.rows.forEach((row) => {
        const cy = y + L.row / 2;
        const sw = svgEl("g", { transform: `translate(${f2(L.pad)},${f2(cy)})` }, legendG);
        const k = row.key, sx = L.swatch;
        const lineSw = (stroke, width, dash) => svgEl("line", { x1: 2, y1: 0, x2: sx - 2, y2: 0, stroke: col(stroke), "stroke-width": width,
          "stroke-dasharray": dash ? dash.join(" ") : "none", "stroke-linecap": "round" }, sw);
        const areaSw = (fill, op, stroke, pattern) => svgEl("rect", { x: 2, y: -9, width: sx - 4, height: 18, fill: pattern || (fill ? col(fill) : "none"),
          "fill-opacity": op != null ? op : 1, stroke: stroke ? col(stroke) : "none", "stroke-width": 2 }, sw);
        const ls = K.layer_styles, ks = K.kind_styles;
        if (k === "rivers") lineSw(ls.rivers.stroke, ls.rivers.width + 1);
        else if (k === "coastline") lineSw(ls.coastline.stroke, ls.coastline.width + 1);
        else if (k === "lakes") areaSw(ls.lakes.fill, 1, ls.lakes.stroke);
        else if (k === "terrain") areaSw(null, 1, null, "url(#hm-hatch)");
        else if (k === "desert") areaSw(null, 1, null, "url(#hm-stipple)");
        else if (k === "forest") areaSw(null, 1, null, "url(#hm-forest)");
        else if (k === "empire") areaSw(ls.territories.fill, 0.35, ls.territories.stroke);
        else if (k === "province") areaSw(ks.province.fill, 0.3, ks.province.stroke);
        else if (k === "borders_historical") lineSw(ls.borders_historical.stroke, ls.borders_historical.width, ls.borders_historical.dash);
        else if (k === "borders_modern") lineSw(ls.borders_modern.stroke, ls.borders_modern.width, ls.borders_modern.dash);
        else if (k === "roads") lineSw(ls.roads.stroke, ls.roads.width, ls.roads.dash);
        else if (k === "trade_route") lineSw(ks.trade_route.stroke, ks.trade_route.width, ks.trade_route.dash);
        else if (k === "military_route") lineSw(ks.military_route.stroke, ks.military_route.width);
        else if (k === "uncertain") lineSw("atlasInk", 2.5, K.uncertain_dash);
        else if (k === "route_uncertain") {   // Phase 2.2: band + dashed line, as an uncertain run of an animated route
          svgEl("line", { x1: 8, y1: 0, x2: sx - 8, y2: 0, stroke: col("atlasUncertain"), "stroke-width": K.routes.draw.band_width_px,
            "stroke-opacity": K.routes.draw.band_opacity, "stroke-linecap": "round" }, sw);
          lineSw("atlasInk", 3, K.uncertain_dash);
        }
        else {
          const ss = symbols.find((x) => x.sy.kind === k);
          if (ss) { const c = ss.inner.cloneNode(true); c.setAttribute("transform", `translate(${f2(sx / 2)},0)`); sw.appendChild(c); }
        }
        const tx = svgEl("text", { x: f2(L.pad + sx + 12), y: f2(cy), "dominant-baseline": "central", "font-family": FONT, "font-weight": 400,
          "font-size": L.text_size, fill: col(K.layer_styles.legend.color) }, legendG);
        tx.textContent = row.text;
        y += L.row;
      });
    }

    /* title cartouche (same look as image mode) */
    if (s.title || s.period_label) {
      const cart = A.el("div", "abs", A.root, {
        left: 64, top: 56, padding: "18px 28px 20px", background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `2px solid ${col("atlasInk")}`, boxShadow: `6px 6px 0 ${col("atlasPaperDeep")}`, maxWidth: (W * 0.55) + "px",
      });
      if (s.title) {
        const t = A.el("div", "", cart, { fontFamily: FONT, fontWeight: 600, fontSize: "46px", lineHeight: 1.1, color: col("atlasInk"), whiteSpace: "nowrap" });
        t.textContent = String(s.title);
        A.field("title", t);
      }
      if (s.period_label) {
        const pl = A.el("div", "", cart, { marginTop: "6px", fontFamily: FONT, fontWeight: 400, fontSize: "22px", letterSpacing: "0.06em", textTransform: "uppercase", color: col("atlasInkSoft"), whiteSpace: "nowrap" });
        pl.textContent = String(s.period_label);
        A.field("period_label", pl);
      }
      Stage.tl.fromTo(cart, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, 0.2);
    }

    /* events → timeline: reveal fades the map in; `place` events time a symbol + its label; the rest follow */
    const evs = (Array.isArray(parse(s.events)) ? parse(s.events) : []).filter((e) => e && typeof e === "object");
    const evAt = (e) => (e.at_s != null ? +e.at_s : e.fallback_s != null ? +e.fallback_s : 0);
    const reveal = evs.find((e) => e.action === "reveal");
    const rAt = reveal ? evAt(reveal) : 0, rDur = reveal ? +reveal.duration_s || 0.8 : 0.8;
    Stage.tl.fromTo(svgTop ? [svg, svgTop.parentNode] : svg, { opacity: 0 }, { opacity: 1, duration: rDur, ease: H.gsapEase((reveal && reveal.ease) || "soft_out"), immediateRender: true }, rAt);
    let k = 0;
    const timing = (id) => {
      const ev = evs.find((e) => e.action === "place" && e.target === id);
      if (ev) return { at: evAt(ev), dur: +ev.duration_s || 0.6, ease: H.gsapEase(ev.ease || "gentle_settle") };
      if (Object.prototype.hasOwnProperty.call(passAt, id)) return { at: passAt[id], dur: 0.5, ease: H.gsapEase("gentle_settle") };
      const at = rAt + rDur + 0.03 * k; k += 1;
      return { at, dur: 0.5, ease: H.gsapEase("gentle_settle") };
    };
    const timed = {};
    symbols.forEach((x) => {
      const tm = timing(x.sy.id); timed[x.sy.id] = tm;
      Stage.tl.fromTo(x.inner, { opacity: 0, scale: 0.2, svgOrigin: "0 0" }, { opacity: 1, scale: 1, svgOrigin: "0 0", duration: tm.dur, ease: tm.ease, immediateRender: true }, tm.at);
    });
    labels.forEach((x) => {
      const tm = timed[x.pl.id] || timing(x.pl.id);
      Stage.tl.fromTo(x.outer, { opacity: 0 }, { opacity: 1, duration: tm.dur, ease: tm.ease, immediateRender: true }, tm.at + tm.dur * 0.35);
    });
    if (legendG) Stage.tl.fromTo(legendG, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, rAt + rDur);

    /* camera: one pure function of time, applied on every seek (preview and export alike). A choreography (Phase 2.2:
       keyframes + follow_route segments) is the planner's track; otherwise the Phase 1.3 single move, unchanged. */
    const track = plan.track;
    if (track) {
      const end = Cc.choreo.trackEnd(track);
      if (end > 0) Stage.tl.to({ _cam: 0 }, { _cam: 1, duration: end, ease: "none" }, 0);
    } else if (move.duration_s > 0) Stage.tl.to({ _cam: 0 }, { _cam: 1, duration: move.duration_s, ease: "none" }, move.at_s);
    const apply = (t) => {
      const cam = track ? Cc.choreo.cameraAt(t, track, vp) : H.cameraAt(t, move, vp);
      const m = H.mapMatrix(cam, vp);
      const tr = `matrix(${m.scale},0,0,${m.scale},${m.tx},${m.ty})`;
      mapGroups.forEach((g) => g.setAttribute("transform", tr));
      strokeGroups.forEach((sg) => {
        sg.g.setAttribute("stroke-width", (sg.width / m.scale).toFixed(4));
        if (sg.dash) sg.g.setAttribute("stroke-dasharray", sg.dash.map((d) => (d / m.scale).toFixed(4)).join(" "));
      });
      symbols.forEach((x) => {
        const xy = H.toViewport(x.sy.u, x.sy.v, cam, vp);
        x.outer.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])})`);
      });
      labels.forEach((x) => {
        const xy = H.toViewport(x.q.u, x.q.v, cam, vp);
        x.outer.setAttribute("transform", `translate(${f2(xy[0] + x.pl.dx)},${f2(xy[1] + x.pl.dy)})`);
      });
      if (routeViews.length) drawRoutes(t, cam, m);
      // The route layer changes in part every frame; a partly invalidated layer is re-rasterised only inside the damaged
      // rect, and Chromium's antialiasing there depends on earlier frames. A sub-pixel shift that differs for every
      // time (< 1e-4 px, a pure function of t) invalidates the whole layer, so each frame is rasterised from scratch.
      if (svgTop) svgTop.setAttribute("transform", `translate(${(((t * 1000) % 97) * 1e-6).toFixed(9)} 0)`);
      Stage._historyCam = cam;
      Stage._historyRoutes = routeState;
    };
    apply(0);
    Stage.onSeek(apply);
    Stage._historyPlan = plan; // read by tests / the preview check
  }

Stage.template({
  name: "history_map",   // label, fields, example: see schema.json
  build(s, A) {
    const H = Stage.history;
    const W = A.W, Hh = A.H;
    const fail = (msg) => {
      const box = A.el("div", "abs", A.root, { left: 80, top: 80, right: 80, padding: "28px 32px", background: "#2a1d1d", color: "#ffd9d0", fontSize: "30px", lineHeight: 1.35, borderRadius: "12px", direction: "ltr", textAlign: "left" });
      box.textContent = "history_map: " + msg;
      if (window.console) console.error("history_map: " + msg);
    };
    if (!H) { fail("Stage.history is not loaded (stage/history-core.js)"); return; }
    if (s.map != null && s.map !== "") { buildMapMode(s, A, fail); return; } // Phase 2.1 map mode
    const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
    const col = (tok) => H.color(tok);
    const FONT = '"Inter", "Vazirmatn", sans-serif'; // bundled fonts only (khordegir/fonts): no network, same glyphs everywhere

    const found = H.asset(String(s.map_asset || ""));
    if (found.error) { fail(found.error); return; }
    const dims = found.asset.dimensions || [1600, 900];
    const mapW = +dims[0], mapH = +dims[1];
    const vp = H.viewport(W, Hh, mapW, mapH, "cover");

    // camera: an explicit move, or a still frame; endpoints are clamped so what is interpolated is what is shown
    const camRaw = parse(s.camera) || {};
    const move = {
      from: H.parseCamera(camRaw.from || camRaw.to),
      to: H.parseCamera(camRaw.to || camRaw.from),
      at_s: +camRaw.at_s || 0,
      duration_s: +camRaw.duration_s || 0,
      ease: camRaw.ease || H.contract.default_ease,
    };
    H.ease(move.ease, 0); // unknown token → throws here (lint blocks it before render)

    /* ---- base map layer (map pixel space, one CSS matrix per frame) */
    const frame = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden", background: col("atlasPaper") });
    const mapLayer = A.el("div", "abs", frame, { left: 0, top: 0, width: mapW, height: mapH, transformOrigin: "0 0" });
    const img = A.el("img", "abs", mapLayer, { left: 0, top: 0, width: mapW, height: mapH });
    img.alt = "";
    img.decoding = "sync";
    img.src = found.url;
    Stage._imgs.push(img); // core waits for decode before the first frame

    // seeded paper grain (map space): the same specks for the same project / slide / seed on every machine
    const r = H.rng(s, "paper");
    const NS = "http://www.w3.org/2000/svg";
    const grain = document.createElementNS(NS, "svg");
    grain.setAttribute("viewBox", `0 0 ${mapW} ${mapH}`);
    grain.setAttribute("width", mapW); grain.setAttribute("height", mapH);
    Object.assign(grain.style, { position: "absolute", left: "0px", top: "0px" });
    for (let i = 0; i < 90; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (r() * mapW).toFixed(2));
      c.setAttribute("cy", (r() * mapH).toFixed(2));
      c.setAttribute("r", (0.8 + r() * 1.8).toFixed(2));
      c.setAttribute("fill", col("atlasInkSoft"));
      c.setAttribute("opacity", (0.10 + r() * 0.16).toFixed(3));
      grain.appendChild(c);
    }
    mapLayer.appendChild(grain);

    /* ---- places (viewport space: symbols keep their size while the map zooms) */
    const overlay = A.el("div", "abs", frame, { left: 0, top: 0, width: W, height: Hh, pointerEvents: "none" });
    const places = (Array.isArray(parse(s.places)) ? parse(s.places) : []).filter((p) => p && typeof p === "object");
    const solid = { high: true, medium: true };
    const pins = places.map((p) => {
      const primary = (p.priority || "primary") === "primary";
      const size = primary ? 26 : 18;
      const pin = A.el("div", "abs", overlay, { left: 0, top: 0, width: 0, height: 0 });
      const dot = A.el("div", "abs", pin, {
        left: -size / 2, top: -size / 2, width: size, height: size, borderRadius: "50%", boxSizing: "border-box",
        background: solid[p.certainty] ? col("atlasRust") : col("atlasPaperLight"),
        border: `${primary ? 5 : 4}px ${solid[p.certainty] ? "solid" : "dashed"} ${col("atlasRust")}`,
        boxShadow: `0 0 0 3px ${col("atlasPaperLight")}`,
      });
      const label = A.el("div", "abs", pin, {
        left: size / 2 + 16, top: -(primary ? 26 : 20), whiteSpace: "nowrap", direction: "ltr",
        fontFamily: FONT, fontWeight: primary ? 600 : 400, fontSize: (primary ? 40 : 30) + "px",
        lineHeight: 1.1, color: col("atlasInk"), textShadow: `0 0 6px ${col("atlasPaperLight")}, 0 0 2px ${col("atlasPaperLight")}`,
      });
      label.textContent = String(p.label || "");
      return { p, pin, dot, label };
    });

    /* ---- title cartouche */
    if (s.title || s.period_label) {
      const cart = A.el("div", "abs", A.root, {
        left: 64, top: 56, padding: "18px 28px 20px", background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `2px solid ${col("atlasInk")}`, boxShadow: `6px 6px 0 ${col("atlasPaperDeep")}`, maxWidth: (W * 0.55) + "px",
      });
      if (s.title) {
        const t = A.el("div", "", cart, { fontFamily: FONT, fontWeight: 600, fontSize: "46px", lineHeight: 1.1, color: col("atlasInk") });
        t.textContent = String(s.title);
        A.field("title", t);
      }
      if (s.period_label) {
        const pl = A.el("div", "", cart, { marginTop: "6px", fontFamily: FONT, fontWeight: 400, fontSize: "22px", letterSpacing: "0.06em", textTransform: "uppercase", color: col("atlasInkSoft") });
        pl.textContent = String(s.period_label);
        A.field("period_label", pl);
      }
      Stage.tl.fromTo(cart, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, 0.2);
    }

    /* ---- events → timeline (explicit timing only; cue-only events use their fallback_s) */
    const evs = (Array.isArray(parse(s.events)) ? parse(s.events) : []).filter((e) => e && typeof e === "object");
    const evAt = (e) => (e.at_s != null ? +e.at_s : e.fallback_s != null ? +e.fallback_s : 0);
    const reveal = evs.find((e) => e.action === "reveal");
    const rAt = reveal ? evAt(reveal) : 0, rDur = reveal ? +reveal.duration_s || 0.8 : 0.8;
    Stage.tl.fromTo(mapLayer, { opacity: 0 }, { opacity: 1, duration: rDur, ease: H.gsapEase((reveal && reveal.ease) || "soft_out"), immediateRender: true }, rAt);
    pins.forEach((pp, i) => {
      const ev = evs.find((e) => e.action === "place" && e.target === pp.p.id);
      const at = ev ? evAt(ev) : rAt + rDur + 0.15 * i;
      const dur = ev ? +ev.duration_s || 0.6 : 0.6;
      const ease = H.gsapEase((ev && ev.ease) || "gentle_settle");
      Stage.tl.fromTo(pp.dot, { opacity: 0, scale: 0.2 }, { opacity: 1, scale: 1, duration: dur, ease, immediateRender: true }, at);
      Stage.tl.fromTo(pp.label, { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: dur, ease, immediateRender: true }, at + dur * 0.35);
    });

    /* ---- camera: one pure function of time, applied on every seek (preview and export alike) */
    if (move.duration_s > 0) Stage.tl.to({ _cam: 0 }, { _cam: 1, duration: move.duration_s, ease: "none" }, move.at_s); // keeps the move inside the clip
    const apply = (t) => {
      const cam = H.cameraAt(t, move, vp);
      const m = H.mapMatrix(cam, vp);
      mapLayer.style.transform = `matrix(${m.scale},0,0,${m.scale},${m.tx},${m.ty})`;
      pins.forEach((pp) => {
        const xy = H.toViewport(+pp.p.x, +pp.p.y, cam, vp);
        pp.pin.style.transform = `translate(${xy[0].toFixed(2)}px,${xy[1].toFixed(2)}px)`;
      });
      Stage._historyCam = cam; // read by tests / the preview check
    };
    apply(0);
    Stage.onSeek(apply);
  },
});
})();
