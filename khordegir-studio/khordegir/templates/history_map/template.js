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

  /* Phase 3.1 — the unit layer of map mode (see the call site in buildMapMode) */
  const UNIT_SYMBOL_PX = 46;          // pack symbol height on screen
  const UNIT_BLOCK_OPACITY = 0.55;    // formation block fill (uncertain units: × 0.5, dashed outline)
  function buildUnits(s, plan, svg, layerG, mapGroups, strokeGroups, mapW, mapH, col, FONT, fail, viewH, dynRoot) {
    const H = Stage.history, UJ = H.units, K = H.contract.carto, Cc = H.carto;
    const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
    const res = { items: [], key: null, dyn: [], sideDyn: [], engage: [], update: null };
    const bp = plan.battle || null;           // Phase 3.2 battle timeline (Stage.history.units.battle.plan)
    const BT = H.contract.units.battle;
    const raw = parse(s.units);
    if (!Array.isArray(raw) || !raw.length) return res;
    if (!UJ) { fail("Stage.history.units is not loaded (stage/history-units.js)"); return res; }
    const g = svgEl("g", { "data-layer": "units" }, null);
    const before = layerG.labels || layerG.legend || null;
    // with animated routes (Phase 2.2) labels / legend live in the second, per-frame <svg> above the routes:
    // insert next to them in whichever <svg> holds them, so units sit above routes and below labels in both cases
    if (before) before.parentNode.insertBefore(g, before); else (dynRoot || svg).appendChild(g);
    const mapG = svgEl("g", { "data-space": "map" }, g);
    mapGroups.push(mapG);
    // Phase 3.2: engagement arrows sit above the formation blocks and below the unit symbols / labels
    const engG = bp && bp.engagements.length ? svgEl("g", { "data-engagements": "1" }, g) : null;
    const viewG = svgEl("g", {}, g);
    const ink = col("atlasInk"), paper = col("atlasPaperLight");
    const items = UJ.plan(s, mapW / mapH);
    const paint = (role, side) => (role === "ink" ? ink : role === "paper" ? paper : role === "side" || role === "side_soft" ? side : "none");
    const shapeEl = (sh, side, parent) => {
      const a = {};
      Object.keys(sh).forEach((k) => { if (k !== "el" && k !== "fill" && k !== "stroke" && k !== "stroke_width") a[k] = sh[k]; });
      a.fill = paint(sh.fill, side);
      a.stroke = paint(sh.stroke, side);
      a["stroke-width"] = sh.stroke_width;
      if (sh.fill === "side_soft") a["fill-opacity"] = 0.35;
      if (sh.stroke === "side_soft") a["stroke-opacity"] = 0.35;
      a["stroke-linecap"] = "round"; a["stroke-linejoin"] = "round";
      return svgEl(sh.el, a, parent);
    };
    for (const it of items) {
      const sym = UJ.symbol(it.pack, it.type);
      if (sym.error) { fail(sym.error); return res; }
      const side = col(it.color);
      const unsure = K.uncertain.indexOf(it.certainty) >= 0;
      const tr = bp && Object.prototype.hasOwnProperty.call(bp.units, it.id) ? bp.units[it.id] : null;
      if (tr && (tr.moves.length || tr.states.length || tr.versions.length > 1)) {   // Phase 3.2: moves / states / strengths
        const d = buildDynUnit(it, tr, sym, side, unsure, mapG, viewG, strokeGroups, col, FONT, shapeEl, ink, paper);
        res.items.push(d.item);
        res.dyn.push(d);
        continue;
      }
      // formation blocks (map pixels: u·mapW, v·mapH; sizes in map-width units → ·mapW)
      const bg = svgEl("g", { "data-unit": String(it.id), fill: side, "fill-opacity": unsure ? UNIT_BLOCK_OPACITY * 0.5 : UNIT_BLOCK_OPACITY,
        stroke: ink, "stroke-linejoin": "round" }, mapG);
      strokeGroups.push({ g: bg, width: 1.6, dash: unsure ? K.uncertain_dash : null });
      const front = svgEl("g", { fill: "none", stroke: side, "stroke-linecap": "round" }, mapG);
      strokeGroups.push({ g: front, width: 4.5, dash: null });
      it.blocks.forEach((b) => {
        const cs = UJ.corners({ x: 0, y: 0, w: b.w, h: b.h, a: b.a }).map(([x, y]) => [b.u * mapW + x * mapW, b.v * mapH + y * mapW]);
        svgEl("path", { d: "M" + cs.map((q) => f2(q[0]) + " " + f2(q[1])).join("L") + "Z" }, bg);
        // the front edge (corner 0 → 1: front-left → front-right) marks the facing
        svgEl("line", { x1: f2(cs[0][0]), y1: f2(cs[0][1]), x2: f2(cs[1][0]), y2: f2(cs[1][1]) }, front);
      });
      // symbol + label (viewport space, constant size)
      const outer = svgEl("g", { "data-unit-symbol": String(it.id) }, viewG);
      const inner = svgEl("g", {}, outer);
      const vb = sym.viewbox, k = UNIT_SYMBOL_PX / vb[3];
      const sg = svgEl("g", { transform: `scale(${k.toFixed(4)})` }, inner);
      sym.frame.forEach((sh) => { const e = shapeEl(sh, side, sg); if (unsure) e.setAttribute("stroke-dasharray", "6 4"); });
      sym.shapes.forEach((sh) => shapeEl(sh, side, sg));
      const lines = [];
      if (it.label) lines.push([String(it.label), 600, 22]);
      if (it.strength_label) lines.push([String(it.strength_label), 400, 18]);
      let y = (vb[1] + vb[3]) * k + 8;
      lines.forEach(([txt, w, size]) => {
        const t = svgEl("text", { x: 0, y: f2(y + size * 0.8), "text-anchor": "middle", "font-family": FONT, "font-weight": w, "font-size": size,
          fill: ink, stroke: paper, "stroke-width": 5, "stroke-linejoin": "round", "paint-order": "stroke" }, inner);
        t.textContent = txt;
        y += size * 1.2;
      });
      res.items.push({ id: it.id, u: it.u, v: it.v, outer, inner, blocks: [bg, front] });
    }
    // sides key (viewport space): one swatch per side; says when positions are schematic. Above the legend box
    // when there is one, else bottom-left. Widths from the bundled-font metrics (Cc.textWidth), no DOM measuring.
    const sides = (parse(s.sides) || []).filter((x) => x && typeof x === "object");
    const colors = UJ.sideColors(sides);
    if (sides.length) {
      const rows = sides.map((x) => [colors[x.id], String(x.label || x.id),
        x.strength && typeof x.strength === "object" ? UJ.strengthLabel(x.strength) : null,
        bp && bp.sides[x.id] && bp.sides[x.id].length > 1 ? bp.sides[x.id] : null]);   // Phase 3.2: strength / losses over time
      const note = items.some((x) => x.placement === "schematic") ? "Unit positions schematic" : null;
      const pad = 14, row = 30, sub = 22, sw = 22, ts = 20, ss = 16;
      let w = 0;
      const vLines = (v) => [v.strength, v.casualties ? "losses: " + v.casualties : null].filter(Boolean);
      rows.forEach(([, t, st, vs]) => {
        const tw = Cc.textWidth(t, ts, 400); if (tw > w) w = tw;
        if (vs) vs.forEach((v) => vLines(v).forEach((x) => { const sx = Cc.textWidth(x, ss, 400); if (sx > w) w = sx; }));
        else if (st) { const sx = Cc.textWidth(st, ss, 400); if (sx > w) w = sx; }
      });
      if (note) { const tw = Cc.textWidth(note, ss, 400); if (tw > w + sw + 10) w = tw - sw - 10; }
      let bh = pad * 2 + (note ? 24 : 0);
      const nSub = (st, vs) => (vs ? Math.max(...vs.map((v) => vLines(v).length)) : st ? 1 : 0);
      rows.forEach(([, , st, vs]) => { bh += row + sub * nSub(st, vs); });
      const bw = pad * 2 + sw + 10 + w;
      const lb = plan.legend && plan.legend.box;
      // aligned with the legend's outer edge (right-hand legends: right edges), kept inside a 24 px safe frame
      const viewW = +svg.getAttribute("width");
      let x0 = lb ? (lb[0] + lb[2] / 2 > viewW / 2 ? lb[0] + lb[2] - bw : lb[0]) : 64;
      x0 = Math.max(24, Math.min(x0, viewW - 24 - bw));
      const portraitKey = viewH > viewW;   // Phase 2.4: above the vertical frame's bottom inset (labels.PORTRAIT)
      if (!lb && portraitKey) x0 = Math.max(24, Math.min(K.label.portrait.side, viewW - 24 - bw));
      let y0 = lb ? lb[1] - bh - 14 : viewH - (portraitKey ? K.label.portrait.bottom : 64) - bh;
      if (lb && y0 < 24) {   // Phase 3.2 fix: a tall legend leaves no room above it → beside it, bottoms aligned
        const right = lb[0] + lb[2] / 2 > viewW / 2;
        x0 = right ? lb[0] - 14 - bw : lb[0] + lb[2] + 14;
        x0 = Math.max(24, Math.min(x0, viewW - 24 - bw));
        y0 = Math.max(24, lb[1] + lb[3] - bh);
      }
      const kg = svgEl("g", { "data-units-key": "1", transform: `translate(${f2(x0)},${f2(y0)})` }, viewG);
      svgEl("rect", { x: 0, y: 0, width: f2(bw), height: f2(bh), fill: col(K.layer_styles.legend.fill), stroke: col(K.layer_styles.legend.stroke),
        "stroke-width": K.layer_styles.legend.width }, kg);
      let y = pad;
      rows.forEach(([tok, t, st, vs]) => {
        const cy = y + row / 2;
        svgEl("rect", { x: pad, y: f2(cy - 8), width: sw, height: 16, fill: col(tok), "fill-opacity": UNIT_BLOCK_OPACITY, stroke: ink, "stroke-width": 1.4 }, kg);
        const tt = svgEl("text", { x: pad + sw + 10, y: f2(cy), "dominant-baseline": "central", "font-family": FONT, "font-size": ts, fill: ink }, kg);
        tt.textContent = t;
        y += row;
        if (vs) {   // one text set per version at the same place; opacities set every frame (versionWeights)
          const sets = vs.map((v) => vLines(v).map((txt, j) => {
            const e = svgEl("text", { x: pad + sw + 10, y: f2(y + sub * j + sub / 2 - 4), "dominant-baseline": "central", "font-family": FONT,
              "font-size": ss, fill: col("atlasInkSoft"), opacity: 0 }, kg);
            e.textContent = txt;
            return e;
          }));
          res.sideDyn.push({ vs, sets });
          y += sub * nSub(st, vs);
        } else if (st) {
          const sx = svgEl("text", { x: pad + sw + 10, y: f2(y + sub / 2 - 4), "dominant-baseline": "central", "font-family": FONT, "font-size": ss, fill: col("atlasInkSoft") }, kg);
          sx.textContent = st;
          y += sub;
        }
      });
      if (note) {
        const nt = svgEl("text", { x: pad, y: f2(y + 14), "dominant-baseline": "central", "font-family": FONT,
          "font-size": ss, "font-style": "italic", fill: col("atlasInkSoft") }, kg);
        nt.textContent = note;
      }
      res.key = kg;
    }
    if (engG) res.engage = bp.engagements.map((e) => buildEngagement(e, engG, col, FONT, items,
      plan.engage_labels && plan.engage_labels[e.id] ? plan.engage_labels[e.id] : [22, 0]));
    res.update = (t, cam, vp) => {   // Phase 3.2: everything below is a pure function of t
      const BB = UJ.battle, st = {};
      res.dyn.forEach((d) => { st[d.item.id] = d.update(t, cam, vp, mapW, mapH); });
      const at = (id) => {
        if (st[id]) return st[id];
        const it = items.find((x) => x.id === id);
        return it ? { u: it.u, v: it.v, state: "active" } : null;
      };
      res.sideDyn.forEach((x) => {
        const wts = BB.versionWeights(x.vs, t);
        x.sets.forEach((set, k) => set.forEach((e) => e.setAttribute("opacity", wts[k].toFixed(4))));
      });
      const eng = res.engage.map((v) => v.update(t, cam, vp, at(v.e.a), at(v.e.b)));
      return { units: st, engagements: eng };
    };
    return res;
  }

  /* Phase 3.2: a unit with moves / state changes / strength changes. Formation blocks are a fixed pool of paths +
     front lines (the most blocks it ever shows), rewritten every frame from Stage.history.units.battle.unitAt; hidden
     ones collapse to nothing. Opacities go on leaves (fill-/stroke-opacity, never a group's opacity). */
  function buildDynUnit(it, tr, sym, side, unsure, mapG, viewG, strokeGroups, col, FONT, shapeEl, ink, paper) {
    const H = Stage.history, UJ = H.units, BT = H.contract.units.battle, TK = BT.token;
    const baseFill = unsure ? UNIT_BLOCK_OPACITY * 0.5 : UNIT_BLOCK_OPACITY;
    const bg = svgEl("g", { "data-unit": String(it.id), fill: side, stroke: ink, "stroke-linejoin": "round" }, mapG);
    strokeGroups.push({ g: bg, width: 1.6, dash: unsure ? H.contract.carto.uncertain_dash : null });
    const front = svgEl("g", { fill: "none", stroke: side, "stroke-linecap": "round" }, mapG);
    strokeGroups.push({ g: front, width: 4.5, dash: null });
    const pool = [];
    for (let i = 0; i < tr.max_blocks; i++) {
      pool.push({ p: svgEl("path", { d: "M0 0Z", "fill-opacity": 0, "stroke-opacity": 0 }, bg),
        l: svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 0, "stroke-opacity": 0 }, front) });
    }
    const outer = svgEl("g", { "data-unit-symbol": String(it.id) }, viewG);
    const inner = svgEl("g", {}, outer);
    const vb = sym.viewbox, k = UNIT_SYMBOL_PX / vb[3];
    const sg = svgEl("g", { transform: `scale(${k.toFixed(4)})` }, inner);
    const shapes = [];
    sym.frame.forEach((sh) => { const e = shapeEl(sh, side, sg); if (unsure) e.setAttribute("stroke-dasharray", "6 4"); shapes.push(e); });
    sym.shapes.forEach((sh) => shapes.push(shapeEl(sh, side, sg)));
    const text = (txt, y, w, size, extra) => {
      const t = svgEl("text", Object.assign({ x: 0, y: f2(y + size * 0.8), "text-anchor": "middle", "font-family": FONT, "font-weight": w, "font-size": size,
        fill: ink, stroke: paper, "stroke-width": 5, "stroke-linejoin": "round", "paint-order": "stroke" }, extra || {}), inner);
      t.textContent = txt;
      return t;
    };
    let y = (vb[1] + vb[3]) * k + TK.gap;
    if (it.label) { text(String(it.label), y, 600, TK.label); y += TK.label * TK.line; }
    // strength / losses: one text set per version (same place), cross-faded by versionWeights
    const sets = tr.versions.map((v) => {
      const out = [];
      let yy = y;
      if (v.strength) { out.push(text(String(v.strength), yy, 400, TK.strength, { opacity: 0 })); yy += TK.strength * TK.line; }
      if (v.casualties) { out.push(text("losses: " + String(v.casualties), yy, 400, TK.strength, { opacity: 0, fill: col("atlasRust") })); }
      return out;
    });
    // state tags above the symbol (one per state event; the current one fades in, the previous one out)
    const ty = vb[1] * k - TK.tag_gap - TK.tag * TK.line;
    const tags = tr.states.map((sv) => {
      if (!sv.tag) return null;
      return text(String(sv.tag).toUpperCase(), ty, 600, TK.tag, { opacity: 0, "letter-spacing": (0.06 * TK.tag).toFixed(2),
        fill: sv.state === "destroyed" || sv.state === "routed" ? col("atlasRust") : ink });
    });
    const item = { id: it.id, u: it.u, v: it.v, outer, inner, blocks: [bg, front], dyn: true };
    const update = (t, cam, vp, mapW, mapH) => {
      const s = UJ.battle.unitAt(tr, t, mapW / mapH);
      pool.forEach((x, i) => {
        const b = s.blocks[i];
        if (!b || !(b.o > 0)) {
          x.p.setAttribute("d", "M0 0Z"); x.p.setAttribute("fill-opacity", "0"); x.p.setAttribute("stroke-opacity", "0");
          x.l.setAttribute("x1", "0"); x.l.setAttribute("y1", "0"); x.l.setAttribute("x2", "0"); x.l.setAttribute("y2", "0");
          x.l.setAttribute("stroke-opacity", "0");
          return;
        }
        const cs = UJ.corners({ x: 0, y: 0, w: b.w, h: b.h, a: b.a }).map(([cx, cy]) => [b.u * mapW + cx * mapW, b.v * mapH + cy * mapW]);
        x.p.setAttribute("d", "M" + cs.map((q) => f2(q[0]) + " " + f2(q[1])).join("L") + "Z");
        x.p.setAttribute("fill-opacity", (baseFill * s.fill * b.o).toFixed(4));
        x.p.setAttribute("stroke-opacity", b.o.toFixed(4));
        x.l.setAttribute("x1", f2(cs[0][0])); x.l.setAttribute("y1", f2(cs[0][1]));
        x.l.setAttribute("x2", f2(cs[1][0])); x.l.setAttribute("y2", f2(cs[1][1]));
        x.l.setAttribute("stroke-opacity", (b.o * (s.fill < 1 ? 0.6 + 0.4 * s.fill : 1)).toFixed(4));
      });
      const xy = H.toViewport(s.u, s.v, cam, vp);
      outer.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])})`);
      shapes.forEach((e) => e.setAttribute("opacity", s.symbol.toFixed(4)));
      sets.forEach((set, i) => set.forEach((e) => e.setAttribute("opacity", s.versions[i].toFixed(4))));
      tags.forEach((e, i) => { if (e) e.setAttribute("opacity", s.tags[i].toFixed(4)); });
      return { u: s.u, v: s.v, facing: s.facing, state: s.state, moving: s.moving, xy };
    };
    return { item, update };
  }

  /* Phase 3.2: an engagement — attack arrow from the target toward the unit it engages (viewport space, constant
     width; drawn by engageAt.p), contact marker at its tip, optional label; uncertain → dashed. Leaves only. */
  const ENG_START_PX = 40, ENG_END_PX = 42, ENG_HEAD_PX = 16;
  function buildEngagement(e, viewG, col, FONT, items, slot) {   // slot: [normal offset, x shift] (Phase 2.4 placer)
    const H = Stage.history, UJ = H.units;
    const itA = items.find((x) => x.id === e.a);
    const stroke = itA ? col(itA.color) : col("atlasInk");
    const halo = col("atlasPaperLight"), rust = col("atlasRust");
    const g = svgEl("g", { "data-engage": e.id }, viewG);
    const dash = e.uncertain ? "10 8" : "none";
    const ln = (c, w, d) => svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 0, stroke: c, "stroke-width": w, "stroke-linecap": "round", "stroke-dasharray": d, "stroke-opacity": 0 }, g);
    const shaft = [ln(halo, 11, dash), ln(stroke, 6, dash)];
    const heads = [[ln(halo, 11, "none"), ln(halo, 11, "none")], [ln(stroke, 6, "none"), ln(stroke, 6, "none")]];
    const mark = svgEl("g", {}, g);
    const rays = [];
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4;
      const c = Math.cos(a), s2 = Math.sin(a);
      rays.push(svgEl("line", { x1: f2(c * 9), y1: f2(s2 * 9), x2: f2(c * (i % 2 ? 15 : 20)), y2: f2(s2 * (i % 2 ? 15 : 20)), stroke: rust,
        "stroke-width": 3.5, "stroke-linecap": "round", "stroke-opacity": 0 }, mark));
    }
    const ring = svgEl("circle", { r: 7, fill: halo, stroke: rust, "stroke-width": 3, "stroke-dasharray": e.uncertain ? "3 3" : "none", "fill-opacity": 0, "stroke-opacity": 0 }, mark);
    let label = null;
    if (e.label) {
      label = svgEl("text", { x: 0, y: 0, "text-anchor": "middle", "dominant-baseline": "central", "font-family": FONT, "font-weight": 600, "font-size": 19,
        "font-style": "italic", fill: col("atlasInk"), stroke: halo, "stroke-width": 5, "stroke-linejoin": "round", "paint-order": "stroke", opacity: 0 }, g);
      label.textContent = String(e.label) + (e.uncertain ? " (?)" : "");
    }
    const setL = (el, x1, y1, x2, y2, op) => {
      el.setAttribute("x1", f2(x1)); el.setAttribute("y1", f2(y1)); el.setAttribute("x2", f2(x2)); el.setAttribute("y2", f2(y2));
      el.setAttribute("stroke-opacity", op.toFixed(4));
    };
    const update = (t, cam, vp, A, B) => {
      const r = UJ.battle.engageAt(e, t);
      let ax = 0, ay = 0, bx = 0, by = 0;
      if (A && B) { [ax, ay] = H.toViewport(A.u, A.v, cam, vp); [bx, by] = H.toViewport(B.u, B.v, cam, vp); }
      const dx = bx - ax, dy = by - ay, L = Math.sqrt(dx * dx + dy * dy);
      const ux = L > 0 ? dx / L : 1, uy = L > 0 ? dy / L : 0;
      const room = L - ENG_START_PX - ENG_END_PX;
      const sx = room > 0 ? ax + ux * ENG_START_PX : (ax + bx) / 2, sy = room > 0 ? ay + uy * ENG_START_PX : (ay + by) / 2;
      const ex = room > 0 ? bx - ux * ENG_END_PX : sx, ey = room > 0 ? by - uy * ENG_END_PX : sy;
      const tx = sx + (ex - sx) * r.p, ty = sy + (ey - sy) * r.p;
      const on = r.o > 0 && room > 0 ? r.o : 0;
      shaft.forEach((el) => setL(el, sx, sy, tx, ty, on));
      const hx = -ux * ENG_HEAD_PX, hy = -uy * ENG_HEAD_PX;
      heads.forEach(([h1, h2]) => {
        setL(h1, tx, ty, tx + hx * 0.9 - hy * 0.6, ty + hy * 0.9 + hx * 0.6, on * (r.p > 0.02 ? 1 : 0));
        setL(h2, tx, ty, tx + hx * 0.9 + hy * 0.6, ty + hy * 0.9 - hx * 0.6, on * (r.p > 0.02 ? 1 : 0));
      });
      const m = r.o * Math.max(0, Math.min(1, (r.p - 0.7) / 0.3));
      mark.setAttribute("transform", `translate(${f2(ex)},${f2(ey)})`);
      rays.forEach((el) => el.setAttribute("stroke-opacity", m.toFixed(4)));
      ring.setAttribute("fill-opacity", m.toFixed(4)); ring.setAttribute("stroke-opacity", m.toFixed(4));
      if (label) {
        label.setAttribute("x", f2((sx + ex) / 2 - uy * slot[0] + slot[1])); label.setAttribute("y", f2((sy + ey) / 2 + ux * slot[0]));
        label.setAttribute("opacity", (r.o * r.p).toFixed(4));
      }
      return { id: e.id, p: r.p, o: r.o, tip: [tx, ty], contact: [ex, ey] };
    };
    return { e, update };
  }

  function buildPhases(bp, box, parent, col, FONT) {
    if (!bp || !bp.phases.length || !box) return null;
    const H = Stage.history, PB = H.contract.units.battle.phase_box;
    const g = svgEl("g", { "data-phases": "1", transform: `translate(${f2(box[0])},${f2(box[1])})` }, parent);
    const rect = svgEl("rect", { x: 0, y: 0, width: f2(box[2]), height: f2(box[3]), fill: col("atlasPaperLight"), stroke: col("atlasInk"),
      "stroke-width": 2, "fill-opacity": 0, "stroke-opacity": 0 }, g);
    const bar = svgEl("rect", { x: 0, y: 0, width: 6, height: f2(box[3]), fill: col("atlasRust"), "fill-opacity": 0 }, g);
    const clip = svgEl("clipPath", { id: "hm-phase-clip" }, g);
    svgEl("rect", { x: 0, y: 0, width: f2(box[2] - PB.pad_x / 2), height: f2(box[3]) }, clip);
    const sets = bp.phases.map((p) => {
      const out = [];
      let y = PB.pad_y;
      const t = (txt, size, w, extra) => {
        const e = svgEl("text", Object.assign({ x: f2(PB.pad_x), y: f2(y + size * 0.8), "font-family": FONT, "font-weight": w, "font-size": size,
          fill: col("atlasInk"), opacity: 0, "clip-path": "url(#hm-phase-clip)" }, extra || {}), g);
        e.textContent = txt;
        out.push(e);
      };
      t(p.kicker, PB.kicker, 600, { fill: col(p.certainty && H.contract.units.battle.uncertain.indexOf(p.certainty) >= 0 ? "atlasRust" : "atlasInkSoft"),
        "letter-spacing": (PB.kicker_ls * PB.kicker).toFixed(2) });
      y += PB.kicker * 1.3 + PB.gap;
      t(p.label, PB.title, 600);
      y += PB.title * 1.2 + PB.gap;
      if (p.caption) t(p.caption, PB.caption, 400, { "font-style": "italic", fill: col("atlasInkSoft") });
      return out;
    });
    const update = (t) => {
      const ops = H.units.battle.phaseAt(bp.phases, t);
      let card = 0;
      ops.forEach((o, i) => { sets[i].forEach((e) => e.setAttribute("opacity", o.toFixed(4))); card = o > card ? o : card; });
      rect.setAttribute("fill-opacity", (0.94 * card).toFixed(4)); rect.setAttribute("stroke-opacity", card.toFixed(4));
      bar.setAttribute("fill-opacity", card.toFixed(4));
      return ops;
    };
    return { g, update };
  }

  /* Phase 2.4 map_transition (twin of history/transitions.py spec / overlay_alpha) */
  function mapTransition(s) {
    let raw = s.map_transition;
    if (typeof raw === "string") { try { raw = JSON.parse(raw); } catch (_) { raw = null; } }
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
    const TT = Stage.history.contract.carto.transitions;
    const d = typeof raw.duration_s === "number" && raw.duration_s > 0 ? raw.duration_s : TT.default_s;
    return { in: TT.in.indexOf(raw.in) >= 0 ? raw.in : "reveal", out: TT.out.indexOf(raw.out) >= 0 ? raw.out : "hold", duration_s: d };
  }
  function overlayAlpha(sp, t, duration, fps) {
    if (!sp) return 1.0;
    let a = 1.0;
    const d = sp.duration_s;
    if (sp.in === "carry") { let u = t / d; u = u < 0 ? 0.0 : u > 1 ? 1.0 : u; a = u * u * (3 - 2 * u); }
    if (sp.out === "clear" && duration !== null) {
      const end = duration - (fps ? 1 / fps : 0); // reaches 0 on the clip's last frame
      let u = (end - t) / d; u = u < 0 ? 0.0 : u > 1 ? 1.0 : u;
      const b = u * u * (3 - 2 * u);
      a = a < b ? a : b;
    }
    return a;
  }

  /* canonical JSON (sorted keys; twin of transitions.canonical_map_key) */
  function canonJSON(v) {
    if (Array.isArray(v)) return "[" + v.map(canonJSON).join(",") + "]";
    if (v && typeof v === "object") return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + canonJSON(v[k])).join(",") + "}";
    return JSON.stringify(v);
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
    const camRaw = Cc.activeCamera(s, W, Hh) || {};   // Phase 2.4: camera_formats[format] or camera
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
    const terr = plan.territories;   // Phase 2.3: territory states (Stage.history.territories)
    if (terr && terr.dynamic) routeLayers.push("territories");   // changing states re-rasterise like routes
    let firstDyn = stack.findIndex((l) => routeLayers.indexOf(l.id) >= 0);
    // Phase 3.2: moving units, changing states / strengths, engagements and phase cards change every frame too: the
    // unit layer (inserted under labels) and everything above it go into the per-frame <svg> for the same reason
    const bp = plan.battle || null;
    const battleMotion = !!bp && (bp.engagements.length > 0 || bp.phases.length > 0 ||
      bp.order.some((id) => bp.units[id].moves.length || bp.units[id].states.length || bp.units[id].versions.length > 1) ||
      Object.keys(bp.sides).some((id) => bp.sides[id].length > 1));
    if (battleMotion) {
      const li = stack.findIndex((l) => l.id === "labels" || l.id === "legend");
      const cand = li >= 0 ? li : stack.length;
      firstDyn = firstDyn >= 0 && firstDyn < cand ? firstDyn : cand;
    }
    // Phase 4.2: a network changes every frame (flow marks, pulses), so it and the layers above it go to the per-frame
    // <svg> too: its own <g data-layer="network"> sits below symbols / labels / legend (cartography.LAYERS unchanged)
    const net = plan.network && H.network ? plan.network : null;
    if (net) {
      const i = stack.findIndex((l) => ["symbols", "labels", "legend"].indexOf(l.id) >= 0);
      const j = i >= 0 ? i : stack.length;
      firstDyn = firstDyn >= 0 && firstDyn < j ? firstDyn : j;
    }
    // Phase 2.4: map_transition (history/transitions.py) — the data layers (from the first non-base layer up) go to the
    // per-frame <svg>, inside their own HTML layer whose CSS opacity overlayAlpha(t) sets: they fade in after a carry
    // cut and out before the slide ends, the base map below stays (no SVG group opacity, no history-dependent raster)
    const mt = mapTransition(s);
    if (mt) {
      const bi = stack.findIndex((l) => K.transitions.base_layers.indexOf(l.id) < 0);
      const j = bi >= 0 ? bi : stack.length;
      firstDyn = firstDyn >= 0 && firstDyn < j ? firstDyn : j;
    }
    let svgTop = null, ovl = null;
    if (firstDyn >= 0 || net) {
      svgTop = svgEl("svg", { width: W, height: Hh, viewBox: `0 0 ${W} ${Hh}`, "data-svg": "routes" });
      Object.assign(svgTop.style, { position: "absolute", left: "0px", top: "0px", overflow: "hidden", willChange: "transform" });
      svg.style.willChange = "transform";
      if (mt) {
        ovl = A.el("div", "abs", box, { left: 0, top: 0, width: W, height: Hh, willChange: "opacity" });
        ovl.setAttribute("data-map-overlay", "1");
        ovl.appendChild(svgTop);
      } else box.appendChild(svgTop);
      svgTop = svgEl("g", { "data-frame-wrap": "1" }, svgTop); // re-inserted every frame: see apply()
    }
    stack.forEach((l, i) => {
      const g = svgEl("g", { "data-layer": l.id, opacity: l.opacity }, svgTop && i >= firstDyn ? svgTop : svg);
      layerG[l.id] = g;
    });
    // Phase 2.4 (HSD 1.10): a camera with min_zoom may zoom out below the cover scale, so the viewport can show beyond
    // the map frame (a wide frame fitted into 9:16). The map is then an inset: a paper mat with a neatline covers
    // everything outside the frame's rectangle, right above the base layers (the data layers draw over it). Screen
    // space, one path per frame from the camera matrix; absent without min_zoom (older scenes draw exactly as before).
    let mat = null;
    if (vp.zmin != null) {
      let lastBase = null;
      stack.forEach((l) => { if (K.transitions.base_layers.indexOf(l.id) >= 0 && layerG[l.id] && layerG[l.id].parentNode === svg) lastBase = layerG[l.id]; });
      const mg = svgEl("g", { "data-map-mat": "1" }, null);
      svg.insertBefore(mg, lastBase ? lastBase.nextSibling : svg.firstChild.nextSibling);
      mat = {
        paper: svgEl("path", { fill: col("atlasPaper"), "fill-rule": "evenodd", stroke: "none" }, mg),
        line: svgEl("rect", { fill: "none", stroke: col(K.layer_styles.legend.stroke), "stroke-width": 2 }, mg),
        key: null,
      };
      // every map-space layer is clipped to the frame (no territory, route or road drawn on the mat)
      const fc = svgEl("clipPath", { id: "hm-frame", clipPathUnits: "userSpaceOnUse" }, defs);
      svgEl("rect", { x: 0, y: 0, width: f2(mapW), height: f2(mapH) }, fc);
    }
    const mapSpace = (lid) => {
      const g = svgEl("g", { "data-space": "map" }, layerG[lid]);
      if (mat) g.setAttribute("clip-path", "url(#hm-frame)");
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
      // Phase 2.4: with a map_transition every beat on the same frame draws the SAME specks (seeded from the project + the
      // map frame, not the slide), so a carry cut does not swap the grain under the viewer's eye
      let r;
      if (mt) {
        const m = /^(.*):(-?\d+):(\d+)$/.exec(String(s._seed || ""));
        r = Stage.fx.rngFor(`${m ? m[1] : ""}:map:${canonJSON(parse(s.map))}:paper`);
      } else r = H.rng(s, "paper");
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
    const terrIds = {};
    if (terr) terr.states.forEach((x) => { terrIds[x.id] = true; });
    items.forEach((it) => {
      const kd = K.kinds[it.kind];
      const lid = kd.layer;
      const g = it.geometry;
      if (!layerG[lid] || vectorLayers.indexOf(lid) < 0 || g.type === "point") return;
      if (Object.prototype.hasOwnProperty.call(animated, String(it.id))) return;
      if (terrIds[String(it.id)]) return;   // territory states are drawn by Stage.history.territories (below)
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

    /* territory states and transitions (Phase 2.3, Stage.history.territories = history/territories.py): dated
       outlines per polity, cross-faded (or morphed when the outlines share a structure) by reveal_territory /
       transition_territory events, with gain / loss / border highlights, claim hatching and certainty edges; one
       label per polity and a date chip. Drawn once, re-styled on every seek (apply below). */
    const terrView = terr && layerG.territories ? H.territories.draw({ svgEl, defs, col, mapW, mapH, tp: terr, FONT,
      mapSpace, clipLand: !!spec.basemap, chip: plan.chip, chipParent: layerG.labels || layerG.legend || layerG.territories }) : null;
    if (terr) {
      let end = 0;
      terr.transitions.forEach((tr) => { const e = tr.t0 + tr.d + (tr.highlight ? tr.hold + H.contract.territories.highlight_fade_s : 0); if (e > end) end = e; });
      terr.states.forEach((x) => { [x.appear, x.vanish].forEach((w) => { if (w && w.t0 + w.d > end) end = w.t0 + w.d; }); });
      if (end > 0) Stage.tl.to({ _terr: 0 }, { _terr: 1, duration: end, ease: "none" }, 0); // keeps the changes inside the clip
    }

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

    /* historical network (Phase 4.2, Stage.history.network = history/network.py): links grow from → to by arc length
       (map space, one <line> per segment like routes: band under uncertain links, highlight underlay, the line in its
       rank width), flow marks at fixed arc positions (viewport space, short light dashes moving along the link),
       hub rings + pulses at the hub sites, highlight_path emphasis. Every value is recomputed from the seek time. */
    const NWJ = H.network, NK = H.contract.network;
    const netScaled = [];   // {el, width, dash}: screen-px stroke widths / dashes, rescaled every frame
    const netState = { links: [], hubs: [] };
    let netView = null;
    if (net) {
      const ng = svgEl("g", { "data-layer": "network" }, null);
      const before = layerG.symbols || layerG.labels || layerG.legend || null;
      if (before && before.parentNode === svgTop) svgTop.insertBefore(ng, before); else svgTop.appendChild(ng);
      const mapG = svgEl("g", { "data-space": "map" }, ng);
      mapGroups.push(mapG);
      const flowG = svgEl("g", { "data-part": "flow" }, ng);
      const hubG = svgEl("g", { "data-part": "hubs" }, ng);
      const segLinesN = (parent, geo) => {
        const out = [];
        for (let j = 0; j < geo.seg.length; j++) {
          if (geo.gap[j] || !(geo.seg[j] > 0)) continue;
          const p0 = geo.pts[j];
          out.push({ j, el: svgEl("line", { x1: f2(p0[0]), y1: f2(p0[1]), x2: f2(p0[0]), y2: f2(p0[1]), visibility: "hidden" }, parent) });
        }
        return out;
      };
      const links = net.links.map((l) => {
        const lg = svgEl("g", { "data-link": l.id }, mapG);
        const grp = (attrs, width, dash) => {
          const el = svgEl("g", Object.assign({ fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, attrs), lg);
          netScaled.push({ el, width, dash: dash || null });
          return el;
        };
        const hl = grp({ stroke: col("atlasHighlight"), "stroke-opacity": 0, "data-part": "highlight" }, l.width + NK.highlight_extra_px);
        const band = l.uncertain ? grp({ stroke: col("atlasUncertain"), "stroke-opacity": RD.band_opacity, "data-part": "band" }, RD.band_width_px) : null;
        const line = grp({ stroke: col(l.color), "stroke-opacity": 1, "data-part": l.uncertain ? "link-uncertain" : "link" }, l.width,
          l.uncertain ? K.uncertain_dash : null);
        const marks = [];
        const nm = l.flow ? l.n * (l.direction === "both" ? 2 : 1) : 0;
        const mg = nm ? svgEl("g", { stroke: col("atlasPaperLight"), "stroke-width": f2(l.width * 0.55 + 1.5), "stroke-linecap": "round", "data-flow": l.id }, flowG) : null;
        for (let k = 0; k < nm; k++) marks.push(svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 0, "stroke-opacity": 0 }, mg));
        return { l, hl: { g: hl, lines: segLinesN(hl, l.geo) }, band: band ? { g: band, lines: segLinesN(band, l.geo) } : null,
          line: { g: line, lines: segLinesN(line, l.geo) }, marks, base: l.rank === "unknown" ? NK.unknown_opacity : 1 };
      });
      const hubs = net.hubs.map((h) => {
        const o = svgEl("g", { "data-hub": h.id }, hubG);
        const dash = h.uncertain || h.kind === "gateway" ? "5 4" : "none";
        const pulse = svgEl("circle", { r: f2(h.r), fill: "none", stroke: col("atlasRust"), "stroke-width": 2, "stroke-opacity": 0 }, o);
        const ring = svgEl("circle", { r: f2(h.r), fill: "none", stroke: col("atlasInk"), "stroke-width": 2.5, "stroke-dasharray": dash, "stroke-opacity": 0 }, o);
        return { h, o, pulse, ring };
      });
      netView = { links, hubs };
      const end = Math.max(net.end, ...net.highlights.map((x) => x.t1 + NK.highlight_fade_s), ...net.hubs.map((x) => x.t + NK.hub_fade_s));
      if (end > 0) Stage.tl.to({ _net: 0 }, { _net: 1, duration: end, ease: "none" }, 0); // keeps the network inside the clip
      // hub sites appear with their hub, link labels when the link has arrived (an explicit `place` event still wins)
      net.hubs.forEach((h) => { if (!(h.site in passAt)) passAt[h.site] = h.t; });
      net.links.forEach((l) => { if (l.label && !(l.id in passAt)) passAt[l.id] = l.label.t; });
    }
    const drawNetwork = (t, cam, m) => {
      const em = NWJ.emphasis(net, t);
      netState.links.length = 0; netState.hubs.length = 0;
      // segment j shown between arc lengths lo and hi (hidden segments collapse to their start: no state from earlier seeks)
      const show = (geo, x, lo, hi) => {
        const j = x.j, c0 = geo.cum[j], c1 = geo.cum[j + 1], P = geo.pts, L = geo.seg[j];
        if (!(hi > c0) || !(lo < c1) || !(hi > lo)) {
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
      netView.links.forEach((v) => {
        const l = v.l, a = NWJ.drawn(l, t), e = em.links[l.id];
        [v.hl, v.band, v.line].forEach((p) => { if (p) p.lines.forEach((x) => show(l.geo, x, 0, a)); });
        v.line.g.setAttribute("stroke-opacity", (v.base * e[1]).toFixed(4));
        v.hl.g.setAttribute("stroke-opacity", (NK.highlight_opacity * e[0]).toFixed(4));
        if (v.band) v.band.g.setAttribute("stroke-opacity", (RD.band_opacity * e[1]).toFixed(4));
        if (v.marks.length) {
          const off = l.direction === "both" ? l.width / 2 + NK.both_gap_px : 0, len = NK.mark_len_px + l.width;
          NWJ.particles(l, t).forEach((q, k) => {
            const el = v.marks[k];
            const xy = H.toViewport(q[2] / mapW, q[3] / mapH, cam, vp);
            const x = xy[0] - q[5] * off, y = xy[1] + q[4] * off;   // the stream's own side: normal (−uy, ux) of its direction
            el.setAttribute("x1", f2(x - q[4] * len)); el.setAttribute("y1", f2(y - q[5] * len));
            el.setAttribute("x2", f2(x)); el.setAttribute("y2", f2(y));
            el.setAttribute("stroke-opacity", (q[6] * e[1]).toFixed(4));
          });
        }
        netState.links.push({ id: l.id, a, hl: e[0], alpha: e[1] });
      });
      netView.hubs.forEach((v) => {
        const hs = NWJ.hubState(v.h, t), al = em.hubs[v.h.id];
        const xy = H.toViewport(v.h.u, v.h.v, cam, vp);
        v.o.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])})`);
        v.ring.setAttribute("stroke-opacity", (hs[0] * al).toFixed(4));
        v.pulse.setAttribute("r", f2(hs[1]));
        v.pulse.setAttribute("stroke-opacity", (hs[2] * al).toFixed(4));
        netState.hubs.push({ id: v.h.id, ring: hs[0] * al, r: hs[1], pulse: hs[2] * al, xy });
      });
      netScaled.forEach((sg) => {
        sg.el.setAttribute("stroke-width", (sg.width / m.scale).toFixed(4));
        if (sg.dash) sg.el.setAttribute("stroke-dasharray", sg.dash.map((d) => (d / m.scale).toFixed(4)).join(" "));
      });
    };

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

    /* units (Phase 3.1): their own <g data-layer="units">, not part of the 2.1 layer stack (cartography.LAYERS is
       unchanged), drawn above the map layers and below labels/legend. Formation blocks live in map space (they zoom
       with the camera); the pack symbol, its label and strength stay a constant size in viewport space.
       Geometry from Stage.history.units.plan (twin of khordegir/history/units.py plan); deterministic. */
    const units = buildUnits(s, plan, svg, layerG, mapGroups, strokeGroups, mapW, mapH, col, FONT, fail, Hh, svgTop);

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
        const tlab = !!(terrView && terrView.labelIds[pl.id]);   // a polity label fades with its states (apply)
        if (tlab) terrView.bindLabel(pl.id, outer);
        labels.push({ pl, q, outer, tlab });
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
      // Phase 2.4: a vertical frame may split a tall legend into two columns (plan.layout, labels.legend_portrait)
      const lay = plan.layout || { legend_cols: 1 };
      const half = lay.legend_cols === 2 ? Math.floor((plan.legend.rows.length + 1) / 2) : plan.legend.rows.length;
      const y0 = y;
      plan.legend.rows.forEach((row, ri) => {
        let xo = 0;
        if (ri >= half) { xo = lay.legend_col_w + K.label.portrait.legend_col_gap; if (ri === half) y = y0; }
        const cy = y + L.row / 2;
        const sw = svgEl("g", { transform: `translate(${f2(L.pad + xo)},${f2(cy)})` }, legendG);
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
        else if (terrView && terrView.legendSwatch(k, sw, sx)) { /* Phase 2.3 territory rows */ }
        else if (k.indexOf("net_") === 0) {   // Phase 4.2 network rows
          const NKc = H.contract.network;
          if (k === "net_trade" || k === "net_migration" || k === "net_other") lineSw(NKc.link_colors[k.slice(4)], NKc.width_px.moderate);
          else if (k === "net_flow") {
            lineSw(NKc.link_colors.trade, NKc.width_px.moderate);
            svgEl("line", { x1: sx / 2 - 6, y1: 0, x2: sx / 2 + 6, y2: 0, stroke: col("atlasPaperLight"), "stroke-width": 4, "stroke-linecap": "round" }, sw);
          } else if (k === "net_width") {
            [["minor", 2, sx * 0.3], ["moderate", sx * 0.36, sx * 0.62], ["major", sx * 0.68, sx - 2]].forEach(([r, x1, x2]) =>
              svgEl("line", { x1: f2(x1), y1: 0, x2: f2(x2), y2: 0, stroke: col(NKc.link_colors.trade), "stroke-width": NKc.width_px[r], "stroke-linecap": "butt" }, sw));
          } else if (k === "net_unknown") lineSw("atlasInk", NKc.width_px.unknown).setAttribute("stroke-opacity", NKc.unknown_opacity);
          else if (k === "net_uncertain") {
            svgEl("line", { x1: 8, y1: 0, x2: sx - 8, y2: 0, stroke: col("atlasUncertain"), "stroke-width": K.routes.draw.band_width_px,
              "stroke-opacity": K.routes.draw.band_opacity, "stroke-linecap": "round" }, sw);
            lineSw("atlasInk", 3, K.uncertain_dash);
          } else if (k === "net_undirected") lineSw("atlasInkSoft", 3);
          else if (k === "net_hub") svgEl("circle", { cx: f2(sx / 2), cy: 0, r: 9, fill: "none", stroke: col("atlasInk"), "stroke-width": 2.5 }, sw);
          else if (k === "net_schematic") lineSw("atlasInkSoft", 2, [2, 5]);
        }
        else {
          const ss = symbols.find((x) => x.sy.kind === k);
          if (ss) { const c = ss.inner.cloneNode(true); c.setAttribute("transform", `translate(${f2(sx / 2)},0)`); sw.appendChild(c); }
        }
        const tx = svgEl("text", { x: f2(L.pad + sx + 12 + xo), y: f2(cy), "dominant-baseline": "central", "font-family": FONT, "font-weight": 400,
          "font-size": L.text_size, fill: col(K.layer_styles.legend.color) }, legendG);
        tx.textContent = row.text;
        y += L.row;
      });
    }

    /* Phase 3.2: phase indicator (top right, the planner's fixed box so labels avoid it): one card frame, one text set
       per phase (kicker "PHASE 2 / 5 · ACCOUNTS DIFFER", label, caption), opacities from Stage.history.units.battle.phaseAt */
    const phaseView = buildPhases(bp, plan.phase_box, svgTop || svg, col, FONT);

    /* title cartouche (same look as image mode). Phase 2.4: in a vertical frame, at the planner's box with the planner's
       line breaks (plan.layout, labels.cartouche_portrait), one nowrap line per div */
    const lay = plan.layout || {};
    const cartRoot = ovl || A.root;   // Phase 2.4: with a map_transition the cartouche fades with the data layers
    if ((s.title || s.period_label) && lay.portrait && plan.cartouche) {
      const CB = K.label.cartouche;
      const cart = A.el("div", "abs", cartRoot, {
        left: plan.cartouche[0], top: plan.cartouche[1], padding: "18px 28px 20px", background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `2px solid ${col("atlasInk")}`, boxShadow: `6px 6px 0 ${col("atlasPaperDeep")}`,
      });
      (lay.title_lines || []).forEach((ln, i) => {
        const t = A.el("div", "", cart, { fontFamily: FONT, fontWeight: 600, fontSize: CB.title + "px", lineHeight: 1.1, color: col("atlasInk"), whiteSpace: "nowrap" });
        t.textContent = ln;
        if (i === 0) A.field("title", t);
      });
      (lay.period_lines || []).forEach((ln, i) => {
        const pl = A.el("div", "", cart, { marginTop: i === 0 ? "6px" : "0px", fontFamily: FONT, fontWeight: 400, fontSize: CB.period + "px", lineHeight: 1.2,
          letterSpacing: "0.06em", color: col("atlasInkSoft"), whiteSpace: "nowrap" });
        pl.textContent = ln;   // already upper-cased by the planner
        if (i === 0) A.field("period_label", pl);
      });
      Stage.tl.fromTo(cart, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, 0.2);
    } else if (s.title || s.period_label) {
      const cart = A.el("div", "abs", cartRoot, {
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
    if (mt && mt.in === "carry") Stage._noClipFade = true;   // the base map is the previous clip's last frame: no clip fade
    const revealed = mt && mt.in === "carry" ? (svgTop ? svgTop.parentNode : null) : (svgTop ? [svg, svgTop.parentNode] : svg);
    if (revealed) Stage.tl.fromTo(revealed, { opacity: 0 }, { opacity: 1, duration: rDur, ease: H.gsapEase((reveal && reveal.ease) || "soft_out"), immediateRender: true }, rAt);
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
    units.items.forEach((x) => {
      const tm = timing(x.id); timed[x.id] = tm;
      Stage.tl.fromTo(x.blocks, { opacity: 0 }, { opacity: 1, duration: tm.dur, ease: tm.ease, immediateRender: true }, tm.at);
      Stage.tl.fromTo(x.inner, { opacity: 0, scale: 0.2, svgOrigin: "0 0" }, { opacity: 1, scale: 1, svgOrigin: "0 0", duration: tm.dur, ease: tm.ease, immediateRender: true }, tm.at);
    });
    if (units.key) Stage.tl.fromTo(units.key, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, rAt + rDur);
    labels.forEach((x) => {
      if (x.tlab) return;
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
    if (battleMotion && bp.end > 0) Stage.tl.to({ _battle: 0 }, { _battle: 1, duration: bp.end, ease: "none" }, 0); // keeps the battle inside the clip
    const apply = (t) => {
      const cam = track ? Cc.choreo.cameraAt(t, track, vp) : H.cameraAt(t, move, vp);
      const m = H.mapMatrix(cam, vp);
      const tr = `matrix(${m.scale},0,0,${m.scale},${m.tx},${m.ty})`;
      mapGroups.forEach((g) => g.setAttribute("transform", tr));
      if (mat) {   // the map frame's screen rectangle; the mat covers the rest of the viewport
        const x0 = f2(m.tx), y0 = f2(m.ty), x1 = f2(m.tx + mapW * m.scale), y1 = f2(m.ty + mapH * m.scale);
        const key = [x0, y0, x1, y1].join(",");
        if (key !== mat.key) {
          mat.key = key;
          mat.paper.setAttribute("d", `M-4 -4H${W + 4}V${Hh + 4}H-4Z M${x0} ${y0}H${x1}V${y1}H${x0}Z`);
          // the neatline sits just outside the frame (stroke over [edge − 2, edge]): at a frame edge on the screen edge it is off-screen
          mat.line.setAttribute("x", f2(+x0 - 1)); mat.line.setAttribute("y", f2(+y0 - 1));
          mat.line.setAttribute("width", f2(+x1 - +x0 + 2)); mat.line.setAttribute("height", f2(+y1 - +y0 + 2));
        }
      }
      strokeGroups.forEach((sg) => {
        sg.g.setAttribute("stroke-width", (sg.width / m.scale).toFixed(4));
        if (sg.dash) sg.g.setAttribute("stroke-dasharray", sg.dash.map((d) => (d / m.scale).toFixed(4)).join(" "));
      });
      symbols.forEach((x) => {
        const xy = H.toViewport(x.sy.u, x.sy.v, cam, vp);
        x.outer.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])})`);
      });
      units.items.forEach((x) => {
        if (x.dyn) return;   // Phase 3.2 dynamic units are placed by units.update below
        const xy = H.toViewport(x.u, x.v, cam, vp);
        x.outer.setAttribute("transform", `translate(${f2(xy[0])},${f2(xy[1])})`);
      });
      if (battleMotion) {
        const bs = units.update ? units.update(t, cam, vp) : { units: {}, engagements: [] };
        bs.phases = phaseView ? phaseView.update(t) : [];
        Stage._historyBattle = bs;
      }
      labels.forEach((x) => {
        const xy = H.toViewport(x.q.u, x.q.v, cam, vp);
        x.outer.setAttribute("transform", `translate(${f2(xy[0] + x.pl.dx)},${f2(xy[1] + x.pl.dy)})`);
      });
      if (routeViews.length) drawRoutes(t, cam, m);
      if (terrView) { terrView.apply(t, m); Stage._historyTerritories = terrView.state; }
      if (netView) drawNetwork(t, cam, m);
      // The route layer changes in part every frame; a partly invalidated layer is re-rasterised only inside the damaged
      // rect, and Chromium's antialiasing there depends on earlier frames. Re-inserting the wrapper gives every shape in
      // it a new paint client, so the whole layer is re-rasterised each frame, and nothing moves. (Phase 2.2 shifted the
      // wrapper by a per-time sub-pixel amount instead: that moved text across Skia's sub-pixel glyph bins and let a glyph
      // run cached at another frame's shift be reused, so a label could depend on earlier frames — history-trade-network
      // rendered twice differed in "… ships to India". A whole-pixel shift is not raster-exact either.)
      if (svgTop) { const host = svgTop.parentNode; host.removeChild(svgTop); host.appendChild(svgTop); }
      // Polish round (trade-network render determinism): the whole map box is re-inserted too. Re-inserting only the
      // per-frame <svg>'s wrapper left the base <svg>, the layers' compositing and the overlay to Chromium's incremental
      // paint, whose raster of a frame still depended on the frames drawn before it (history-map-layers frame 15 gave
      // three different PNGs after seeking 15, 14 → 15 or 0 … 15, with an identical DOM; history-trade-network frame 224
      // and the battle / route "cold render" frames 179–249 varied the same way between sessions). A re-inserted box
      // gets new layout objects, paint clients and compositing decisions every frame, so each frame is painted and
      // rasterised from scratch — the same as a first (cold) frame — and the PNG is a pure function of the seek time.
      { const host = box.parentNode, next = box.nextSibling; host.removeChild(box); host.insertBefore(box, next); }
      if (ovl) { const a = overlayAlpha(mt, t, +s.duration > 0 ? +s.duration : null, Stage.fps || 30); ovl.style.opacity = a.toFixed(4); Stage._historyOverlay = a; }
      Stage._historyCam = cam;
      Stage._historyRoutes = routeState;
      if (netView) Stage._historyNetwork = netState;
    };
    if (mat) mapGroups.forEach((g) => g.setAttribute("clip-path", "url(#hm-frame)"));   // groups made without mapSpace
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
