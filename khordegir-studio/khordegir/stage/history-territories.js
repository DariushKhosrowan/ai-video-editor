/* Historical documentary visual system — territory states and transitions, Stage side (Phase 2.3).
   Included by history-core.js (same folder) after history-carto.js / history-units.js, so every Stage page that loads
   history-core gets it without another <script> tag.

   Stage.history.territories:
   - the data half (plan, alphas, highlight envelope, morph interpolation, polity labels, legend rows, date chip) —
     each function the twin of khordegir/history/territories.py (same operations, same order); tests run this file in
     node and compare (tests/test_history_territories.py);
   - draw(ctx): the territory states of history_map map mode, built once, then re-styled by apply(t, m) on every seek.
     Fades use fill-opacity / stroke-opacity on the elements (never group opacity), widths and dashes are screen px
     (rescaled by the camera matrix), and every element is set every frame, so the DOM is a pure function of t.
   No clock, no Math.random, no network, no DOM measuring. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  if (!S || !S.history) return;
  const H = S.history;
  const HC = root.HISTORY_CONTRACT;
  const TC = HC.territories;
  const K = HC.carto;
  const T = H.territories = { version: HC.engine_version };

  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const eventStart = (ev) => (isNum(ev.at_s) ? +ev.at_s : isNum(ev.fallback_s) ? +ev.fallback_s : 0.0);
  const easeOf = (ev) => (typeof ev.ease === "string" && has(HC.ease_tokens, ev.ease) ? ev.ease : HC.default_ease);
  const durOf = (ev) => (isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : 0.0);
  const ids = (v) => (Array.isArray(v) ? v.filter((x) => typeof x === "string") : []);
  const toUnitFn = (frame, space) => (space === "normalized" || !frame) ? ((x, y) => [+x, +y]) : frame.toUnit;

  T.isState = (f) => isObj(f) && TC.kinds.indexOf(f.kind) >= 0 && f.polity != null;

  T.polityList = function (scene) {
    const out = [];
    const raw = Array.isArray(scene.polities) ? scene.polities : [];
    raw.forEach((p, i) => {
      if (!isObj(p) || typeof p.id !== "string") return;
      const col = TC.colors.indexOf(p.color) >= 0 ? p.color : TC.polity_colors[i % TC.polity_colors.length];
      const pr = TC.priorities.indexOf(p.priority) >= 0 ? p.priority : TC.default_priority;
      out.push({ id: p.id, label: typeof p.label === "string" ? p.label : null, color: col,
        hatch: TC.hatch_angles[i % TC.hatch_angles.length], priority: pr, label_at: p.label_at === undefined ? null : p.label_at });
    });
    return out;
  };

  function ringsPx(geom, frame, mw, mh) {
    const f = toUnitFn(frame, geom.space || "lonlat");
    const polys = geom.type === "polygon" ? [geom.coordinates] : geom.coordinates;
    const rings = [], shape = [];
    polys.forEach((poly) => {
      const s = [];
      poly.forEach((ring) => {
        rings.push(ring.map((q) => { const uv = f(q[0], q[1]); return [uv[0] * mw, uv[1] * mh]; }));
        s.push(ring.length);
      });
      shape.push(s);
    });
    return [rings, shape];
  }
  const win = (t0, d, ease) => ({ t0, d, ease });
  const sameShape = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  /* territories.plan */
  T.plan = function (scene, frame, mw, mh) {
    const pols = T.polityList(scene);
    const polBy = {};
    pols.forEach((p) => { polBy[p.id] = p; });
    const states = [];
    (scene.features || []).forEach((f) => {
      if (!T.isState(f) || !isObj(f.geometry) || ["polygon", "multipolygon"].indexOf(f.geometry.type) < 0) return;
      const pol = has(polBy, f.polity) ? polBy[f.polity] : null;
      if (!pol) return;
      let rs;
      try { rs = ringsPx(f.geometry, frame, mw, mh); } catch (_) { return; }
      const cert = f.certainty === undefined ? null : f.certainty;
      const status = TC.statuses.indexOf(f.status) >= 0 ? f.status : TC.default_status;
      const boundary = TC.boundaries.indexOf(f.boundary) >= 0 ? f.boundary : (has(TC.default_boundary, cert) ? TC.default_boundary[cert] : "conjectural");
      states.push({ id: String(f.id), polity: pol.id, kind: f.kind, status, boundary, certainty: cert,
        uncertain: K.uncertain.indexOf(cert) >= 0, color: pol.color, hatch: pol.hatch, rings: rs[0], shape: rs[1],
        appear: null, vanish: null });
    });
    if (!states.length) return null;
    const byId = {};
    states.forEach((s) => { byId[s.id] = s; });
    const evs = (Array.isArray(scene.events) ? scene.events : []).filter(isObj);
    const transitions = [], chip = [];
    evs.forEach((ev, i) => {
      const act = ev.action;
      if (TC.actions.indexOf(act) < 0) return;
      const t0 = eventStart(ev), d = durOf(ev), ease = easeOf(ev);
      if (act === "reveal_territory") {
        const st = typeof ev.target === "string" && has(byId, ev.target) ? byId[ev.target] : null;
        if (!st || st.appear !== null) return;
        st.appear = win(t0, d, ease);
      } else {
        const frm = ids(ev.from).filter((x) => has(byId, x));
        const to = ids(ev.to).filter((x) => has(byId, x));
        if (!frm.length) return;
        const change = TC.changes.indexOf(ev.change) >= 0 ? ev.change : "replace";
        let mode = TC.modes.indexOf(ev.mode) >= 0 ? ev.mode : TC.default_mode;
        if (mode === "morph" && !(frm.length === 1 && to.length === 1 && sameShape(byId[frm[0]].shape, byId[to[0]].shape))) mode = TC.default_mode;
        const hold = isNum(ev.hold_s) && +ev.hold_s >= 0 && +ev.hold_s <= TC.max_hold_s ? +ev.hold_s : TC.default_hold_s;
        frm.forEach((x) => { if (byId[x].vanish === null) byId[x].vanish = mode === "morph" ? win(t0, 0.0, ease) : win(t0, d, ease); });
        to.forEach((x) => { if (byId[x].appear === null) byId[x].appear = mode === "morph" ? win(t0 + d, 0.0, ease) : win(t0, d, ease); });
        const subj = change === "expansion" && to.length ? byId[to[0]].polity : byId[frm[0]].polity;
        const mineFrom = frm.filter((x) => byId[x].polity === subj), mineTo = to.filter((x) => byId[x].polity === subj);
        const sc = change === "expansion" ? [mineTo, mineFrom] : change === "loss" ? [mineFrom, mineTo] : [[], []];
        transitions.push({ id: String(ev.id), change, mode, t0, d, ease, hold, from: frm, to, highlight: TC.highlight[change],
          subject: subj, shown: sc[0], cut: sc[1] });
      }
      if (typeof ev.date_label === "string" && ev.date_label.trim()) chip.push({ t0, d, ease, text: ev.date_label.trim(), i });
    });
    chip.sort((a, b) => (a.t0 - b.t0) || (a.i - b.i));
    chip.forEach((c) => { delete c.i; });
    const used = pols.filter((p) => states.some((s) => s.polity === p.id));
    return { polities: used, states, transitions, chip, dynamic: states.some((s) => s.appear !== null || s.vanish !== null) };
  };

  T.alphaAt = function (w, t) {
    if (w === null || w === undefined) return 1.0;
    if (w.d <= 0) return t >= w.t0 ? 1.0 : 0.0;
    return H.ease(w.ease, (t - w.t0) / w.d);
  };
  T.stateAlpha = function (st, t) {
    let a = T.alphaAt(st.appear, t);
    if (st.vanish !== null) a = a * (1.0 - T.alphaAt(st.vanish, t));
    return a;
  };
  T.envelope = function (tr, t) {
    const t0 = tr.t0, d = tr.d;
    if (t < t0) return 0.0;
    if (d > 0 && t < t0 + d) return H.ease(tr.ease, (t - t0) / d);
    const e = t - (t0 + d + tr.hold);
    if (e <= 0) return 1.0;
    const r = 1.0 - e / TC.highlight_fade_s;
    return r > 0 ? r : 0.0;
  };
  T.morphProgress = function (tr, t) {
    if (tr.mode !== "morph" || tr.d <= 0 || t < tr.t0 || t >= tr.t0 + tr.d) return null;
    return H.ease(tr.ease, (t - tr.t0) / tr.d);
  };
  T.morphRings = (a, b, p) => a.map((ra, i) => ra.map((q, j) => { const r = b[i][j]; return [q[0] + (r[0] - q[0]) * p, q[1] + (r[1] - q[1]) * p]; }));
  T.polityAlpha = function (tp, polity, t) {
    let total = 0.0;
    tp.states.forEach((s) => { if (s.polity === polity) total = total + T.stateAlpha(s, t); });
    tp.transitions.forEach((tr) => {
      if (T.morphProgress(tr, t) !== null) {
        const sid = tr.from[0];
        if (tp.states.some((s) => s.id === sid && s.polity === polity)) total = 1.0;
      }
    });
    return total < 1.0 ? total : 1.0;
  };
  const CHIP_FADE_MAX_S = 1.3;   // = territories.py CHIP_FADE_MAX_S (each date fade: half its event, at most this)
  const chipHalf = (c) => (c.d / 2 < CHIP_FADE_MAX_S ? c.d / 2 : CHIP_FADE_MAX_S);
  T.chipAlphas = function (tp, t) {
    const ch = tp.chip;
    return ch.map((c, k) => {
      let a = T.alphaAt({ t0: c.t0 + c.d / 2, d: chipHalf(c), ease: c.ease }, t);
      if (k + 1 < ch.length) {
        const n = ch[k + 1], hn = chipHalf(n);
        a = a * (1.0 - T.alphaAt({ t0: hn === n.d / 2 ? n.t0 : n.t0 + n.d / 2 - hn, d: hn, ease: n.ease }, t));
      }
      return a;
    });
  };

  /* labels, legend, chip */
  T.polityAnchor = function (tp, scene, frame, mw, mh, pol) {
    const la = pol.label_at;
    if (Array.isArray(la) && la.length === 2 && la.every(isNum)) { const uv = toUnitFn(frame, "lonlat")(la[0], la[1]); return [uv[0], uv[1]]; }
    const feats = {};
    (scene.features || []).forEach((f) => { if (isObj(f)) feats[String(f.id)] = f; });
    const mine = tp.states.filter((s) => s.polity === pol.id);
    let held = mine.filter((s) => s.status === "controlled");
    if (!held.length) held = mine;
    let best = null, bestArea = -1.0;
    held.forEach((s) => {
      s.rings.forEach((ring) => {
        let x0 = ring[0][0], x1 = ring[0][0], y0 = ring[0][1], y1 = ring[0][1];
        ring.forEach((q) => { if (q[0] < x0) x0 = q[0]; if (q[0] > x1) x1 = q[0]; if (q[1] < y0) y0 = q[1]; if (q[1] > y1) y1 = q[1]; });
        const a = (x1 - x0) * (y1 - y0);
        if (a > bestArea) { best = s.id; bestArea = a; }
      });
    });
    if (best === null) return null;
    const an = H.carto.labelAnchor(feats[best], frame);
    return an ? [an[0], an[1]] : null;
  };
  T.labelRequests = function (tp, scene, frame, mw, mh, visible) {
    if (visible.indexOf("labels") < 0 || visible.indexOf("territories") < 0) return [];
    const lc = K.label_classes.territory;
    const out = [];
    tp.polities.forEach((p) => {
      if (!p.label || !p.label.trim()) return;
      const an = T.polityAnchor(tp, scene, frame, mw, mh, p);
      if (!an) return;
      out.push({ id: p.id, text: p.label, cls: "territory", u: an[0], v: an[1], rank: K.priority_rank[p.priority] + lc.rank, mode: "area", r: 0.0 });
    });
    return out;
  };
  T.legendRows = function (rows, scene, tp, visible) {
    rows = rows.map((r) => Object.assign({}, r));
    if (visible.indexOf("territories") < 0) return rows;
    const plain = {};
    (scene.features || []).forEach((f) => { if (isObj(f) && TC.kinds.indexOf(f.kind) >= 0 && !T.isState(f)) plain[f.kind] = true; });
    rows = rows.filter((r) => !(r.layer === "territories" && TC.kinds.indexOf(r.key) >= 0 && !plain[r.key]));
    const upto = visible.slice(0, visible.indexOf("territories") + 1);
    let pos = 0;
    while (pos < rows.length && upto.indexOf(rows[pos].layer) >= 0 && rows[pos].key !== "route_uncertain" && rows[pos].key !== "uncertain") pos += 1;
    const add = tp.polities.map((p) => ({ key: "polity:" + p.id, layer: "territories", text: p.label || p.id }));
    const present = {};
    tp.states.forEach((s) => {
      if (s.status === "claimed") present.claimed = true;
      if (s.boundary === "approximate" || s.boundary === "conjectural") present[s.boundary] = true;
    });
    tp.transitions.forEach((tr) => { if (tr.highlight) present[tr.highlight] = true; if (tr.mode === "morph") present.morph = true; });
    TC.legend_order.forEach((k) => { if (present[k]) add.push({ key: "territory_" + k, layer: "territories", text: TC.legend_text[k] }); });
    return rows.slice(0, pos).concat(add, rows.slice(pos));
  };
  T.chipBox = function (tp, cbox) {
    if (!tp.chip.length) return null;
    const CP = TC.chip, CB = K.label.cartouche;
    let w = 0.0;
    tp.chip.forEach((c) => { const x = H.carto.textWidth(c.text, CP.size, CP.weight); if (x > w) w = x; });
    const y0 = cbox ? cbox[1] + cbox[3] + CP.gap : CB.top;
    return [CB.left, y0, w + 2 * CP.pad_x, CP.size * K.label.line_height + 2 * CP.pad_y];
  };

  /* ------------------------------------------------------------------ drawing (history_map map mode) */
  const f2 = (x) => x.toFixed(2);
  const pathD = (rings) => {
    let d = "";
    rings.forEach((pts) => {
      if (!pts || pts.length < 2) return;
      pts.forEach((p, i) => { d += (i === 0 ? "M" : "L") + f2(p[0]) + " " + f2(p[1]); });
      d += "Z";
    });
    return d;
  };

  /* ctx: {svgEl, layer (territories <g>), mapSpace(lid) → map-space <g>, defs, col(token), mapW, mapH, clipLand (bool),
     tp (plan.territories), chip (plan.chip box), chipParent (viewport <g>), FONT}. Returns {apply(t, m), bindLabel}. */
  T.draw = function (ctx) {
    const { svgEl, defs, col, mapW, mapH, tp } = ctx;
    const D = TC.draw;
    const g = ctx.mapSpace("territories");
    g.setAttribute("data-territories", "1");
    const scaled = [];   // {el, width, dash}: screen-px widths / dashes, rescaled every frame
    const els = [];      // {el, attr, base, fn(t)}: opacity attributes set every frame
    const stroke = (parent, attrs, width, dash) => {
      const el = svgEl("path", Object.assign({ fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round" }, attrs), parent);
      scaled.push({ el, width, dash: dash || null });
      return el;
    };
    // one hatch pattern per polity (map space; its own angle, so two claims over one area cross-hatch)
    const hatchId = {};
    tp.polities.forEach((p, i) => {
      const id = `ht-hatch-${i}`;
      const sp = D.hatch_spacing;
      const pat = svgEl("pattern", { id, patternUnits: "userSpaceOnUse", width: sp, height: sp, patternTransform: `rotate(${p.hatch})` }, defs);
      svgEl("line", { x1: 0, y1: 0, x2: 0, y2: sp, stroke: col(p.color), "stroke-width": D.hatch_width }, pat);
      hatchId[p.id] = `url(#${id})`;
    });
    const byId = {};
    const views = tp.states.map((st) => {
      byId[st.id] = st;
      const d = pathD(st.rings);
      const outer = svgEl("g", { "data-state": st.id, "data-polity": st.polity, "data-status": st.status, "data-boundary": st.boundary }, g);
      if (ctx.clipLand) outer.setAttribute("clip-path", "url(#hm-land)");
      const c = col(st.color);
      const fillBase = st.status === "claimed" ? 0 : D.fill_opacity * (st.uncertain ? K.uncertain_fill_factor : 1);
      const parts = [];
      const fill = svgEl("path", { d, "fill-rule": "evenodd", fill: c, stroke: "none" }, outer);
      parts.push([fill, "fill-opacity", fillBase]);
      if (st.status === "claimed") {
        const h = svgEl("path", { d, "fill-rule": "evenodd", fill: hatchId[st.polity], stroke: "none", "data-part": "claim-hatch" }, outer);
        parts.push([h, "fill-opacity", D.hatch_opacity]);
      }
      if (st.boundary === "approximate") {
        D.feather.forEach(([w, op]) => parts.push([stroke(outer, { d, stroke: c, "data-part": "feather" }, w, null), "stroke-opacity", op]));
      } else if (st.boundary === "conjectural") {
        parts.push([stroke(outer, { d, stroke: hatchId[st.polity], "data-part": "conjectural-band" }, D.conjectural_band, null), "stroke-opacity", D.conjectural_band_opacity]);
      }
      const coreW = st.status === "claimed" ? D.claimed_width : st.boundary === "conjectural" ? D.conjectural_width : st.boundary === "approximate" ? null : D.defined_width;
      const coreDash = st.status === "claimed" ? D.claimed_dash : st.boundary === "conjectural" ? D.conjectural_dash : (st.uncertain ? K.uncertain_dash : null);
      if (coreW !== null) parts.push([stroke(outer, { d, stroke: c, "data-part": "border" }, coreW, coreDash), "stroke-opacity", 1]);
      else if (st.status !== "claimed" && st.uncertain) parts.push([stroke(outer, { d, stroke: c, "data-part": "border" }, D.feather[2][0], K.uncertain_dash), "stroke-opacity", 0.6]);
      return { st, outer, parts };
    });
    // transition highlights (gain / loss masked by the other outline: no polygon clipping is computed)
    let mk = 0;
    const mask = (rings) => {
      const id = `ht-mask-${mk++}`;
      const m = svgEl("mask", { id, maskUnits: "userSpaceOnUse", maskContentUnits: "userSpaceOnUse", x: f2(-mapW), y: f2(-mapH), width: f2(3 * mapW), height: f2(3 * mapH) }, defs);
      svgEl("rect", { x: f2(-mapW), y: f2(-mapH), width: f2(3 * mapW), height: f2(3 * mapH), fill: "#fff" }, m);
      svgEl("path", { d: pathD(rings), "fill-rule": "evenodd", fill: "#000" }, m);
      return `url(#${id})`;
    };
    const ringsOf = (list) => { const out = []; list.forEach((sid) => byId[sid].rings.forEach((r) => out.push(r))); return out; };
    const highlights = [];
    const morphs = [];
    tp.transitions.forEach((tr) => {
      const hl = tr.highlight;
      if (hl === "gain" || hl === "loss") {
        const shown = tr.shown, cut = tr.cut;   // the subject polity's own outlines (absorbed neighbours do not count)
        if (!shown.length) return;
        const wrap = svgEl("g", { "data-highlight": hl, "data-transition": tr.id }, g);
        if (ctx.clipLand) wrap.setAttribute("clip-path", "url(#hm-land)");
        const inner = cut.length ? svgEl("g", { mask: mask(ringsOf(cut)) }, wrap) : wrap;
        const p = svgEl("path", { d: pathD(ringsOf(shown)), "fill-rule": "evenodd", fill: col(hl === "gain" ? D.gain_color : D.loss_color), stroke: "none" }, inner);
        // a morph moves one outline onto the other: the highlight follows the moving outline (the area gained so far =
        // moving shape minus the old outline; lost so far = old outline minus the moving shape) instead of showing the
        // end state before the border reaches it (render-coverage round, history-showcase)
        let follow = null;
        if (tr.mode === "morph" && cut.length) {
          const moving = hl === "gain" ? p : defs.querySelector(`#ht-mask-${mk - 1} path`);
          follow = { el: moving, rest: pathD(ringsOf(hl === "gain" ? shown : cut)) };
        }
        highlights.push({ tr, el: p, attr: "fill-opacity", base: hl === "gain" ? D.gain_opacity : D.loss_opacity, follow });
      } else if (hl === "new_border" || hl === "old_border") {
        const list = hl === "new_border" ? tr.to : tr.from;
        const wrap = svgEl("g", { "data-highlight": hl, "data-transition": tr.id }, g);
        if (ctx.clipLand) wrap.setAttribute("clip-path", "url(#hm-land)");   // outlines drawn loosely over the sea
        const p = stroke(wrap, { d: pathD(ringsOf(list)), stroke: col(D.flash_color) }, D.flash_width, hl === "old_border" ? D.old_border_dash : null);
        highlights.push({ tr, el: p, attr: "stroke-opacity", base: 1 });
      }
      if (tr.mode === "morph") {
        const a = byId[tr.from[0]], b = byId[tr.to[0]];
        const wrap = svgEl("g", { "data-morph": tr.id }, g);
        if (ctx.clipLand) wrap.setAttribute("clip-path", "url(#hm-land)");
        const fill = svgEl("path", { d: pathD(a.rings), "fill-rule": "evenodd", fill: col(a.color), stroke: "none", visibility: "hidden" }, wrap);
        const line = stroke(wrap, { d: pathD(a.rings), stroke: col("atlasInk"), visibility: "hidden" }, D.morph_width, D.morph_dash);
        // the moving fill runs from the old state's fill opacity to the new one's (a claim has none), so neither end of
        // the morph steps in opacity
        const base = (st) => (st.status === "claimed" ? 0 : D.fill_opacity * (st.uncertain ? K.uncertain_fill_factor : 1));
        morphs.push({ tr, a, b, fill, line, fillA: base(a), fillB: base(b) });
      }
    });
    // date chip (viewport space, fixed box from the plan)
    let chipView = null;
    if (ctx.chip && ctx.chipParent) {
      const [cx, cy, cw, chh] = ctx.chip;
      const CP = TC.chip;
      const cg = svgEl("g", { "data-territory-chip": "1", transform: `translate(${f2(cx)},${f2(cy)})` }, ctx.chipParent);
      const box = svgEl("rect", { x: 0, y: 0, width: f2(cw), height: f2(chh), fill: col("atlasPaperLight"), stroke: col("atlasInk"), "stroke-width": 2 }, cg);
      const texts = tp.chip.map((c) => {
        const t = svgEl("text", { x: f2(CP.pad_x), y: f2(chh / 2), "dominant-baseline": "central", "font-family": ctx.FONT, "font-weight": CP.weight,
          "font-size": CP.size, fill: col("atlasInk") }, cg);
        t.textContent = c.text;
        return t;
      });
      chipView = { box, texts };
    }
    // legend swatches for the territory rows (the template's legend calls api.legendSwatch for keys it does not know)
    const lh = svgEl("pattern", { id: "ht-hatch-legend", patternUnits: "userSpaceOnUse", width: 7, height: 7, patternTransform: "rotate(35)" }, defs);
    svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 7, stroke: col("atlasInk"), "stroke-width": 1.6 }, lh);
    const polBy = {};
    tp.polities.forEach((p) => { polBy[p.id] = p; });
    const legendSwatch = (key, sw, sx) => {
      const rect = (a) => svgEl("rect", Object.assign({ x: 2, y: -9, width: sx - 4, height: 18 }, a), sw);
      const line = (a) => svgEl("line", Object.assign({ x1: 2, y1: 0, x2: sx - 2, y2: 0, "stroke-linecap": "round" }, a), sw);
      if (key.indexOf("polity:") === 0) {
        const p = polBy[key.slice(7)];
        if (!p) return false;
        rect({ fill: col(p.color), "fill-opacity": 0.4, stroke: col(p.color), "stroke-width": 2.4 });
        return true;
      }
      switch (key) {
        case "territory_claimed": rect({ fill: "url(#ht-hatch-legend)", stroke: col("atlasInk"), "stroke-width": 2, "stroke-dasharray": D.claimed_dash.join(" ") }); return true;
        case "territory_approximate": D.feather.forEach(([w, op]) => line({ stroke: col("atlasInk"), "stroke-width": w * 0.6, "stroke-opacity": op })); return true;
        case "territory_conjectural":
          line({ stroke: "url(#ht-hatch-legend)", "stroke-width": D.conjectural_band, "stroke-linecap": "butt" });
          line({ stroke: col("atlasInk"), "stroke-width": D.conjectural_width, "stroke-dasharray": D.conjectural_dash.join(" ") }); return true;
        case "territory_gain": rect({ fill: col(D.gain_color), "fill-opacity": D.gain_opacity }); return true;
        case "territory_loss": rect({ fill: col(D.loss_color), "fill-opacity": D.loss_opacity }); return true;
        case "territory_new_border": line({ stroke: col(D.flash_color), "stroke-width": D.flash_width }); return true;
        case "territory_old_border": line({ stroke: col(D.flash_color), "stroke-width": D.flash_width, "stroke-dasharray": D.old_border_dash.join(" ") }); return true;
        case "territory_morph": rect({ fill: "none", stroke: col("atlasInk"), "stroke-width": D.morph_width, "stroke-dasharray": D.morph_dash.join(" ") }); return true;
        default: return false;
      }
    };
    const labelEls = {};
    const api = {
      labelIds: tp.polities.reduce((o, p) => { o[p.id] = true; return o; }, {}),
      bindLabel(id, el) { labelEls[id] = el; },
      legendSwatch,
      state: [],
      apply(t, m) {
        api.state = [];
        views.forEach((v) => {
          const a = T.stateAlpha(v.st, t);
          v.parts.forEach(([el, attr, base]) => el.setAttribute(attr, (base * a).toFixed(4)));
          v.outer.setAttribute("visibility", a > 0 ? "visible" : "hidden");
          api.state.push([v.st.id, a]);
        });
        highlights.forEach((h) => {
          h.el.setAttribute(h.attr, (h.base * T.envelope(h.tr, t)).toFixed(4));
          if (h.follow) {
            const p = T.morphProgress(h.tr, t);
            if (p === null) h.follow.el.setAttribute("d", h.follow.rest);
            else {
              const a = byId[h.tr.from[0]], b = byId[h.tr.to[0]];
              h.follow.el.setAttribute("d", pathD(T.morphRings(a.rings, b.rings, p)));
            }
          }
        });
        morphs.forEach((x) => {
          const p = T.morphProgress(x.tr, t);
          if (p === null) {
            x.fill.setAttribute("visibility", "hidden"); x.line.setAttribute("visibility", "hidden");
            x.fill.setAttribute("d", pathD(x.a.rings)); x.line.setAttribute("d", pathD(x.a.rings));
            return;
          }
          const d = pathD(T.morphRings(x.a.rings, x.b.rings, p));
          x.fill.setAttribute("d", d); x.line.setAttribute("d", d);
          x.fill.setAttribute("fill-opacity", (x.fillA + (x.fillB - x.fillA) * p).toFixed(4));
          x.fill.setAttribute("visibility", "visible"); x.line.setAttribute("visibility", "visible");
        });
        Object.keys(labelEls).forEach((id) => labelEls[id].setAttribute("opacity", T.polityAlpha(tp, id, t).toFixed(4)));
        if (chipView) {
          const al = T.chipAlphas(tp, t);
          let mx = 0;
          al.forEach((a, k) => { chipView.texts[k].setAttribute("fill-opacity", a.toFixed(4)); if (a > mx) mx = a; });
          // the box stays once the first date has shown (a date chip that blinks between dates would read as a gap)
          const first = tp.chip.length ? T.alphaAt(tp.chip[0], t) : 0;
          chipView.box.setAttribute("fill-opacity", first.toFixed(4));
          chipView.box.setAttribute("stroke-opacity", first.toFixed(4));
          void mx;
        }
        scaled.forEach((sg) => {
          sg.el.setAttribute("stroke-width", (sg.width / m.scale).toFixed(4));
          if (sg.dash) sg.el.setAttribute("stroke-dasharray", sg.dash.map((x) => (x / m.scale).toFixed(4)).join(" "));
        });
      },
    };
    return api;
  };
})();
