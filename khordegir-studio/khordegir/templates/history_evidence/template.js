/* history_evidence — one evidence still with its provenance (Phase 5.1; schema.json "history_scene": true).
   Draws the scene's evidence record named by evidence_view.show: the registry image fitted on the atlas paper, a
   provenance tag inside the image's top-left corner (ORIGINAL, REPLICA, RECONSTRUCTION, ILLUSTRATION, SYNTHETIC
   FIXTURE … + a plain qualifier; dashed rust frame for anything made later) and a caption card (label · date, where
   it is held / what it is based on, the asset credit).

   The tag is a child of the image group: it fades in and out WITH the image, so a reconstruction is never on screen
   without its label. The first block is Stage.history.evidence, the JS twin of khordegir/history/evidence.py (tag
   texts, caption lines, layout boxes; tests/test_history_evidence.py runs it in node and compares). It lives in the
   template file so no locked Stage file changes; constants come from HISTORY_CONTRACT.evidence. Everything is a pure
   function of the slide data and the seek time: no clock, no Math.random. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  const H = S && S.history;
  if (!H || !H.contract || !H.contract.evidence || !H.carto) return;
  const EC = H.contract.evidence;
  const L = EC.layout;
  const tw = (t, size, weight, ls) => H.carto.textWidth(t, size, weight, ls || 0.0);
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
  const E = {};

  const view = (slide) => { const v = parse(slide.evidence_view); return isObj(v) ? v : {}; };
  E.record = function (slide) {
    const all = parse(slide.evidence);
    const items = (Array.isArray(all) ? all : []).filter(isObj);
    const sid = view(slide).show;
    if (sid === undefined || sid === null) return items.length === 1 ? items[0] : null;
    for (const e of items) if (e.id === sid) return e;
    return null;
  };
  E.tagText = function (ev) {
    const st = ev.status;
    const t = Object.prototype.hasOwnProperty.call(EC.tag, st) ? EC.tag[st] : ["UNKNOWN STATUS", ""];
    let word = t[0];
    const note = t[1];
    if (ev.kind === "photograph" && (st === "authentic" || st === "restoration")) word = st === "authentic" ? EC.photo_tag : "RESTORED PHOTOGRAPH";
    return [word, note];
  };
  E.captionLines = function (ev, asset) {
    let title = String(ev.label || "");
    if (ev.date_label) title = title + " · " + String(ev.date_label);
    const lines = [{ role: "title", text: title }];
    const st = ev.status;
    if (EC.originals.indexOf(st) >= 0 && ev.holder) {
      let meta = String(ev.holder);
      if (ev.accession) meta = meta + ", " + String(ev.accession);
      lines.push({ role: "meta", text: meta });
    } else if (EC.made.indexOf(st) >= 0 && ev.basis) {
      lines.push({ role: "meta", text: "Based on: " + String(ev.basis) });
    }
    if (asset) {
      let credit = String(asset.attribution || asset.creator || "");
      const lic = String(asset.license || "");
      if (lic) credit = (credit ? credit + " · " : "") + lic;
      if (credit) lines.push({ role: "credit", text: credit });
    }
    return lines;
  };
  const sizeOf = (role) => ({ title: [L.cap_title, 600], meta: [L.cap_meta, 400], credit: [L.cap_credit, 400] })[role];
  E.fitText = function (text, size, weight, maxW) {
    if (tw(text, size, weight) <= maxW) return text;
    let words = text.split(" ");
    while (words.length > 1) {
      words = words.slice(0, -1);
      const t = words.join(" ") + " …";
      if (tw(t, size, weight) <= maxW) return t;
    }
    return words[0];
  };
  E.plan = function (slide, asset, width, height) {
    const ev = E.record(slide);
    if (ev === null) throw new Error("evidence_view.show names no evidence record (or the slide has several and no show)");
    const v = view(slide);
    const k = Math.min(width, height) / 1080.0;
    const dims = (asset && asset.dimensions) || [1600, 900];
    const iw = +dims[0], ih = +dims[1];
    const m = L.margin * k, top = L.top * k, gap = L.gap * k;
    const showCap = v.caption === undefined ? true : v.caption !== "hidden";
    const lines = showCap ? E.captionLines(ev, asset) : [];
    const capMax = Math.min(width - 2 * m, L.cap_max_w * k);
    const pad = L.cap_pad * k;
    const bd = L.border * k;   // the card's and the tag's border (inside their border-box)
    const outLines = [];
    let capH = 0.0, capW = 0.0;
    lines.forEach((ln) => {
      const sw = sizeOf(ln.role), size = sw[0], weight = sw[1];
      const t = E.fitText(ln.text, size * k, weight, capMax - 2 * pad - 2 * bd);
      const w = tw(t, size * k, weight);
      const h = size * k * L.cap_line;
      outLines.push({ role: ln.role, text: t, size: size * k, weight, w, h });
      capH += h;
      if (w > capW) capW = w;
    });
    let capBox = null;
    if (outLines.length) { capW = capW + 2 * pad + 2 * bd; capH = capH + 2 * pad + 2 * bd; }
    const availH = height - top - m - (outLines.length ? (capH + gap) : 0.0);
    const availW = width - 2 * m;
    let s = availW / iw;
    if (ih * s > availH) s = availH / ih;
    const w = iw * s, h = ih * s;
    const x = (width - w) / 2;
    const y = top + (availH - h) / 2;
    const img = [x, y, w, h];
    if (outLines.length) {
      capBox = [x, y + h + gap, capW, capH];
      if (capW > w) capBox[0] = (width - capW) / 2;
    }
    const wn = E.tagText(ev), word = wn[0], note = wn[1];
    let tagBox = null, tag = null;
    if (v.provenance !== "hidden" || ev.status !== "authentic") {
      const ts = L.tag_size * k, ns = L.tag_note_size * k;
      const ww = tw(word, ts, 600, L.tag_ls);
      const nw = note ? tw(note, ns, 400) : 0.0;
      const px = L.tag_pad_x * k, py = L.tag_pad_y * k;
      const tW = (ww > nw ? ww : nw) + 2 * px + 2 * bd;
      const tH = ts * 1.2 + (note ? ns * 1.25 : 0.0) + 2 * py + 2 * bd;
      const ins = L.tag_inset * k;
      tagBox = [x + ins, y + ins, tW, tH];
      tag = { word, note, size: ts, note_size: ns, ls: L.tag_ls,
        color: Object.prototype.hasOwnProperty.call(EC.tag_color, ev.status) ? EC.tag_color[ev.status] : "atlasRust",
        dashed: EC.made.indexOf(ev.status) >= 0 };
    }
    return { id: ev.id === undefined ? null : ev.id, status: ev.status === undefined ? null : ev.status, k, image: img,
      tag_box: tagBox, tag, caption_box: capBox, lines: outLines, fade_s: L.fade_s };
  };
  H.evidence = E;
})();

/* Stage.history.annotations — JS twin of khordegir/history/annotate.py (Phase 5.2): annotation marks, strips,
   detail insets and callout labels placed in frame px on the evidence still, the reveal / hide schedule and the raw
   progress at a time. Constants from HISTORY_CONTRACT.annotations; same operations in the same order as Python, so
   tests/test_history_annotations.py finds the plans bit-identical. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  const H = S && S.history;
  if (!H || !H.contract || !H.contract.annotations || !H.evidence || !H.carto) return;
  const AC = H.contract.annotations;
  const L = AC.layout;
  const E = H.evidence;
  const tw = (t, size, weight) => H.carto.textWidth(t, size, weight, 0.0);
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  const num = (v) => typeof v === "number" && isFinite(v);
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
  const hit = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
  const A = {};

  A.items = function (slide) { const a = parse(slide.evidence_annotations); return Array.isArray(a) ? a.filter(isObj) : []; };
  A.qualifier = function (an) {
    const key = (an.reading || "observation") + "|" + an.certainty;
    if (Object.prototype.hasOwnProperty.call(AC.qualifier, key)) return AC.qualifier[key];
    return an.reading === "interpretation" ? "interpretation" : "";
  };
  A.zoomText = function (z) {
    const q = Math.floor(z * 10 + 0.5) / 10;
    return "×" + (q === Math.floor(q) ? String(Math.trunc(q)) : String(q));
  };
  const fit = (text, size, weight, maxW) => { const t = E.fitText(text, size, weight, maxW); return [t, t !== text]; };
  const pad = (b, p) => [b[0] - p, b[1] - p, b[2] + 2 * p, b[3] + 2 * p];
  /* content maps (annotate.content_map / busy): coarse image busyness grids, only for exactly the asset file they were
     made from (sha256) */
  A.contentMap = function (asset) {
    if (!isObj(asset) || !isObj(AC.content)) return null;
    const cm = Object.prototype.hasOwnProperty.call(AC.content, String(asset.id)) ? AC.content[String(asset.id)] : null;
    if (!isObj(cm) || !asset.sha256 || cm.sha256 !== asset.sha256) return null;
    return { cols: cm.cols | 0, rows: cm.rows | 0, cells: cm.cells.map((row) => Array.from(row, (ch) => +ch)) };
  };
  A.busy = function (cm, img, b) {
    if (cm === null || b[2] <= 0 || b[3] <= 0) return 0.0;
    const cols = cm.cols, rows = cm.rows, cells = cm.cells;
    const cw = img[2] / cols;
    const ch = img[3] / rows;
    let tot = 0.0;
    for (let r = 0; r < rows; r++) {
      const y0 = img[1] + r * ch;
      const oy = Math.min(b[1] + b[3], y0 + ch) - Math.max(b[1], y0);
      if (oy <= 0) continue;
      const row = cells[r];
      for (let c = 0; c < cols; c++) {
        const v = row[c];
        if (v === 0) continue;
        const x0 = img[0] + c * cw;
        const ox = Math.min(b[0] + b[2], x0 + cw) - Math.max(b[0], x0);
        if (ox <= 0) continue;
        tot += v * ox * oy;
      }
    }
    return tot / (9 * b[2] * b[3]);
  };
  A.mark = function (an, img, k) {
    const [ix, iy, iw, ih] = img;
    const sh = an.shape;
    if (sh === "point" || sh === "circle") {
      const p = an.point;
      const x = ix + +p[0] * iw, y = iy + +p[1] * ih;
      const r = sh === "point" ? L.marker_r * k : +an.r * iw;
      return { kind: sh, cx: x, cy: y, r, bbox: [x - r, y - r, 2 * r, 2 * r], perimeter: 2 * Math.PI * r };
    }
    if (sh === "box" || sh === "underline" || sh === "detail") {
      const b = an.box;
      const x = ix + +b[0] * iw, y = iy + +b[1] * ih, w = +b[2] * iw, h = +b[3] * ih;
      if (sh === "underline") {
        const ly = y + h + L.underline_gap * k;
        return { kind: sh, x1: x, x2: x + w, y: ly, bbox: [x, y, w, ly - y], perimeter: w };
      }
      return { kind: sh, x, y, w, h, bbox: [x, y, w, h], perimeter: 2 * (w + h) };
    }
    if (sh === "polygon") {
      const pts = an.points.map((p) => [ix + +p[0] * iw, iy + +p[1] * ih]);
      let x0 = pts[0][0], y0 = pts[0][1], x1 = pts[0][0], y1 = pts[0][1];
      for (const p of pts) { if (p[0] < x0) x0 = p[0]; if (p[1] < y0) y0 = p[1]; if (p[0] > x1) x1 = p[0]; if (p[1] > y1) y1 = p[1]; }
      let per = 0.0;
      const n = pts.length;
      for (let i = 0; i < n; i++) {
        const a = pts[i], b = pts[(i + 1) % n];
        per += Math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]));
      }
      return { kind: sh, pts, bbox: [x0, y0, x1 - x0, y1 - y0], perimeter: per };
    }
    return null;
  };
  function slot(s, b, w, h, g) {
    const [bx, by, bw, bh] = b;
    const cx = bx + bw / 2, cy = by + bh / 2, d = g * 0.7;
    switch (s) {
      case "E": return [bx + bw + g, cy - h / 2];
      case "W": return [bx - g - w, cy - h / 2];
      case "NE": return [bx + bw + d, by - d - h];
      case "SE": return [bx + bw + d, by + bh + d];
      case "NW": return [bx - d - w, by - d - h];
      case "SW": return [bx - d - w, by + bh + d];
      case "N": return [cx - w / 2, by - g - h];
      default: return [cx - w / 2, by + bh + g];
    }
  }
  const inside = (b, W, Hh, m) => b[0] >= m && b[1] >= m && b[0] + b[2] <= W - m && b[1] + b[3] <= Hh - m;
  A.leader = function (mark, target) {
    const tx = target[0] + target[2] / 2, ty = target[1] + target[3] / 2;
    let sx, sy;
    if (mark.kind === "point" || mark.kind === "circle") {
      const dx = tx - mark.cx, dy = ty - mark.cy;
      const ln = Math.sqrt(dx * dx + dy * dy);
      if (ln <= 0) return null;
      sx = mark.cx + dx * mark.r / ln; sy = mark.cy + dy * mark.r / ln;
    } else {
      const b = mark.bbox;
      const cx = b[0] + b[2] / 2, cy = b[1] + b[3] / 2;
      const dx = tx - cx, dy = ty - cy;
      let t = 1.0;
      if (dx !== 0) t = Math.min(t, (b[2] / 2) / Math.abs(dx));
      if (dy !== 0) t = Math.min(t, (b[3] / 2) / Math.abs(dy));
      sx = cx + dx * t; sy = cy + dy * t;
    }
    const ex = Math.min(Math.max(sx, target[0]), target[0] + target[2]);
    const ey = Math.min(Math.max(sy, target[1]), target[1] + target[3]);
    return [sx, sy, ex, ey];
  };
  const segHits = function (s, b) {
    if (s === null) return false;
    const x0 = s[0], y0 = s[1], dx = s[2] - s[0], dy = s[3] - s[1];
    let t0 = 0.0, t1 = 1.0;
    for (const [p, q] of [[-dx, x0 - b[0]], [dx, b[0] + b[2] - x0], [-dy, y0 - b[1]], [dy, b[1] + b[3] - y0]]) {
      if (p === 0) { if (q <= 0) return false; } else {
        const r = q / p;
        if (p < 0) { if (r >= t1) return false; if (r > t0) t0 = r; } else { if (r <= t0) return false; if (r < t1) t1 = r; }
      }
    }
    return t0 < t1;
  };
  A.segHits = segHits;
  const segLen = (s) => { if (s === null) return 0.0; const dx = s[2] - s[0], dy = s[3] - s[1]; return Math.sqrt(dx * dx + dy * dy); };
  const start = (ev, dur) => num(ev.at_s) ? +ev.at_s : num(ev.fallback_s) ? +ev.fallback_s : num(ev.at) ? +ev.at * dur : 0.0;
  A.schedule = function (slide) {
    const dur = num(slide.duration) ? +slide.duration : 0.0;
    const out = {};
    A.items(slide).forEach((a) => { out[String(a.id)] = { reveal: null, hide: null }; });
    const evs = parse(slide.events);
    (Array.isArray(evs) ? evs : []).forEach((ev) => {
      if (!isObj(ev) || AC.actions.indexOf(ev.action) < 0) return;
      const tg = Array.isArray(ev.targets) ? ev.targets : (ev.target ? [ev.target] : []);
      const t0 = start(ev, dur);
      const d = num(ev.duration_s) ? +ev.duration_s : 0.0;
      const st = num(ev.stagger_s) ? +ev.stagger_s : 0.0;
      const key = ev.action === "reveal_annotation" ? "reveal" : "hide";
      tg.forEach((t, i) => {
        if (Object.prototype.hasOwnProperty.call(out, String(t)) && out[String(t)][key] === null) out[String(t)][key] = [t0 + i * st, d];
      });
    });
    return out;
  };
  A.progress = function (win, t) {
    let mark, lab;
    if (win.reveal === null || win.reveal === undefined) { mark = 1.0; lab = 1.0; } else {
      const [s, d] = win.reveal;
      const p = d <= 0 ? 1.0 : Math.min(1.0, Math.max(0.0, (t - s) / d));
      mark = Math.min(1.0, p / L.reveal_mark);
      lab = Math.min(1.0, Math.max(0.0, (p - L.reveal_label0) / (1 - L.reveal_label0)));
    }
    let hide = 0.0;
    if (win.hide !== null && win.hide !== undefined) {
      const [s, d] = win.hide;
      hide = d <= 0 ? (t >= s ? 1.0 : 0.0) : Math.min(1.0, Math.max(0.0, (t - s) / d));
    }
    return { mark, label: lab, hide };
  };
  A.span = function (win) {   // annotate.window_span
    const s = win.reveal ? win.reveal[0] : 0.0;
    const e = win.hide ? win.hide[0] + win.hide[1] : Infinity;
    return [s, e];
  };
  const meet = (a, b) => a[0] < b[1] && b[0] < a[1];
  A.plan = function (slide, asset, width, height) {
    const ep = E.plan(slide, asset, width, height);
    const k = ep.k, img = ep.image;
    const [ix, iy, iw, ih] = img;
    const m = L.margin * k;
    const shown = ep.id;
    const win = A.schedule(slide);
    const cm = A.contentMap(asset);
    const ALL = [0.0, Infinity];
    const obst = [], texts = [], leads = [];   // [geometry, on-screen span]
    if (ep.tag_box) { obst.push([ep.tag_box.slice(), ALL]); texts.push([ep.tag_box.slice(), ALL]); }
    if (ep.caption_box) { obst.push([ep.caption_box.slice(), ALL]); texts.push([ep.caption_box.slice(), ALL]); }
    const ans = A.items(slide).filter((a) => a.record === shown);
    const out = [];
    ans.forEach((a) => {
      const mk = A.mark(a, img, k);
      const rd = a.reading || "observation";
      out.push({ id: String(a.id), shape: a.shape === undefined ? null : a.shape, reading: rd, qualifier: A.qualifier(a),
        color: Object.prototype.hasOwnProperty.call(AC.color, rd) ? AC.color[rd] : "atlasRust", dashed: rd === "interpretation",
        mark: mk, label: null, leader: null, leader_len: 0.0, inset: null, strip: null,
        window: Object.prototype.hasOwnProperty.call(win, String(a.id)) ? win[String(a.id)] : { reveal: null, hide: null } });
      if (mk !== null) obst.push([pad(mk.bbox, L.region_pad * k), A.span(out[out.length - 1].window)]);
    });
    ans.forEach((a, i) => {
      const o = out[i];
      if (!(a.transcription || a.translation)) return;
      const sin = L.strip_in * k, p = L.strip_pad * k, bd = L.strip_border * k;
      const sw = iw - 2 * sin;
      const lines = [];
      [["transcription", "transcription", L.strip_tr, 600], ["translation", "translation", L.strip_tl, 400],
        ["credit", "credit", L.strip_credit, 400]].forEach(([role, key, size, weight]) => {
        if (!a[key]) return;
        let text = String(a[key]);
        if (role === "transcription") text = "“" + text + "”";
        else if (role === "translation") text = "Translation: " + text;
        const [t, cut] = fit(text, size * k, weight, sw - 2 * p - 2 * bd);
        lines.push({ role, text: t, cut, size: size * k, weight, h: size * k * L.strip_line });
      });
      let sh = 0.0;
      for (const ln of lines) sh += ln.h;
      sh = sh + 2 * p + 2 * bd;
      o.strip = { box: [ix + sin, iy + ih - sin - sh, sw, sh], lines };
      const sp = A.span(o.window);
      obst.push([o.strip.box.slice(), sp]);
      texts.push([o.strip.box.slice(), sp]);
    });
    ans.forEach((a, i) => {
      const o = out[i], mk = o.mark;
      if (a.shape !== "detail" || mk === null) return;
      const sp = A.span(o.window);
      const z0 = num(a.zoom) ? +a.zoom : L.zoom;
      const rw = mk.w, rh = mk.h;
      const capW = (width - 2 * m) * L.inset_max_w;
      const capH = height * L.inset_max_h;
      const ts = L.inset_text * k, tp = L.inset_pad * k;
      const q = o.qualifier;
      const band = ts * 1.25 * (q ? 2 : 1) + 2 * tp;
      const g = L.inset_gap * k, ins = L.inset_in * k;
      let box = null;
      let bz = 0.0;
      let busiest = null;   // [box, zoom, cost]: the quietest inside-corner place over QUIET, the last resort
      let z = z0;
      if (rw * z > capW) z = capW / rw;
      if (rh * z > capH) z = capH / rh;
      let w = rw * z, h = rh * z + band;
      const freeInset = (b) => {
        if (!inside(b, width, height, m)) return false;
        if (obst.some(([t, s2]) => meet(sp, s2) && hit(b, t))) return false;
        const seg = A.leader(mk, b);
        return !(texts.some(([t, s2]) => meet(sp, s2) && segHits(seg, t)) || leads.some(([l2, s2]) => meet(sp, s2) && segHits(l2, b)));
      };
      for (let step = 0; step < L.zoom_steps; step++) {
        if (step > 0) { z = z * L.zoom_shrink; if (z < L.min_zoom) break; }
        w = rw * z; h = rh * z + band;
        const outside = [[ix + iw + g, iy], [ix - g - w, iy], [ix + iw + g, iy + ih - h], [ix - g - w, iy + ih - h],
          [ix + iw - w, iy - g - h], [ix + iw / 2 - w / 2, iy - g - h], [ix, iy - g - h],
          [ix + iw - w, iy + ih + g]];
        const corners = [[ix + iw - ins - w, iy + ins], [ix + iw - ins - w, iy + ih - ins - h], [ix + ins, iy + ih - ins - h]];
        for (const [cx, cy] of outside) {
          const b = [cx, cy, w, h];
          if (freeInset(b)) { box = b; break; }
        }
        if (box === null) {
          let best = null;
          for (const [cx, cy] of corners) {
            const b = [cx, cy, w, h];
            if (freeInset(b)) {
              const c2 = A.busy(cm, img, b);
              if (best === null || c2 < best[1]) best = [b, c2];
            }
          }
          if (best !== null) {
            if (best[1] <= AC.quiet) { box = best[0]; bz = best[1]; }
            else if (busiest === null || best[1] < busiest[2]) busiest = [best[0], z, best[1]];
          }
        }
        if (box !== null) break;
      }
      if (box === null && busiest !== null) { box = busiest[0]; z = busiest[1]; bz = busiest[2]; w = rw * z; h = rh * z + band; }
      const tail = " · " + A.zoomText(z);
      const [lab, cut1] = fit(String(a.label || ""), ts, 400, w - 2 * tp - tw(tail, ts, 400));
      const [note, cut2] = q ? fit(q, ts, 400, w - 2 * tp) : ["", false];
      const cut = cut1 || cut2;
      o.inset = { placed: box !== null, box, zoom: z, zoom_text: A.zoomText(z), src: [mk.x, mk.y, rw, rh], band,
        text: lab + tail, note, cut, text_size: ts, busy: bz };
      if (box !== null) { obst.push([box, sp]); texts.push([box, sp]); o.leader = A.leader(mk, box); o.leader_len = segLen(o.leader); if (o.leader !== null) leads.push([o.leader, sp]); }
    });
    ans.forEach((a, i) => {
      const o = out[i], mk = o.mark;
      if (a.shape === "detail" || mk === null) return;
      const sp = A.span(o.window);
      const size = L.label_size * k, p = L.label_pad * k;
      const q = o.qualifier;
      const tail = q ? " · " + q : "";
      const [lab, cut] = fit(String(a.label || ""), size, 400, L.label_max_w * k - 2 * p - tw(tail, size, 400));
      const text = lab + tail;
      const w = tw(text, size, 400) + 2 * p;
      const h = size * L.label_line + 2 * p;
      const base = pad(mk.bbox, L.region_pad * k);
      const g = L.leader * k;
      const ring = [];
      for (const rk of [1.0, L.ring2]) {
        for (const s of AC.slots) {
          const [x, y] = slot(s, base, w, h, g * rk);
          ring.push([rk === 1.0 ? s : s + "2", [x, y, w, h]]);
        }
      }
      const cx = base[0] + base[2] / 2, cy = base[1] + base[3] / 2;
      const px0 = Math.min(Math.max(cx - w / 2, m), width - m - w);
      const paper = [["PE", [ix + iw + g, cy - h / 2, w, h]], ["PW", [ix - g - w, cy - h / 2, w, h]]];
      for (let j = 0; j < L.paper_rows; j++) {
        paper.push(["PN" + String(j), [px0, iy - g - h - j * (h + g / 2), w, h]]);
        paper.push(["PS" + String(j), [px0, iy + ih + g + j * (h + g / 2), w, h]]);
      }
      const off = ring.filter((c) => !hit(c[1], img)), on = ring.filter((c) => hit(c[1], img));
      const freeLabel = (name, b, longOk) => {
        if (!inside(b, width, height, m)) return false;
        if (obst.some(([t, s2]) => meet(sp, s2) && hit(b, t))) return false;
        const seg = A.leader(mk, b);
        if (name[0] === "P" && !longOk && segLen(seg) > L.paper_max_leader * k) return false;
        return !(texts.some(([t, s2]) => meet(sp, s2) && segHits(seg, t)) || leads.some(([l2, s2]) => meet(sp, s2) && segHits(l2, b)));
      };
      // off the image first; then the quietest free slot on it (if quiet); then the paper with a long leader; then
      // the least busy slot on the image (annotate.plan)
      let found = null, lb = 0.0;
      for (const [name, b] of off.concat(paper)) {
        if (freeLabel(name, b, a.callout === "paper")) { found = [name, b]; break; }
      }
      let best = null;
      if (found === null) {
        for (const [name, b] of on) {
          if (freeLabel(name, b, false)) {
            const c2 = A.busy(cm, img, b);
            if (best === null || c2 < best[2]) best = [name, b, c2];
          }
        }
        if (best !== null && best[2] <= AC.quiet) { found = [best[0], best[1]]; lb = best[2]; }
      }
      if (found === null && cm !== null) {   // annotate._scan: the content-aware grid search around the mark
        const st = L.scan_step * h;
        const rmax = L.paper_max_leader * k;
        const n = Math.floor(rmax / st);
        const qx = base[0] + base[2] / 2, qy = base[1] + base[3] / 2;
        let q = null;
        for (let iy = -n; iy < n + 1; iy++) {
          for (let ix2 = -n; ix2 < n + 1; ix2++) {
            const b = [qx + ix2 * st - w / 2, qy + iy * st - h / 2, w, h];
            if (hit(b, base)) continue;
            const ln = segLen(A.leader(mk, b));
            if (ln > rmax || !freeLabel("Q", b, false)) continue;
            const bz = A.busy(cm, img, b);
            const cost = bz + L.scan_lead_w * ln / rmax;
            if (q === null || cost < q[3]) q = ["Q", b, bz, cost];
          }
        }
        if (q !== null && q[2] <= AC.quiet) { found = [q[0], q[1]]; lb = q[2]; }
        if (q !== null && (best === null || q[2] < best[2])) best = [q[0], q[1], q[2]];
      }
      if (found === null && a.callout !== "paper") {
        for (const [name, b] of paper) {
          if (freeLabel(name, b, true)) { found = [name, b]; break; }
        }
      }
      if (found === null && best !== null) { found = [best[0], best[1]]; lb = best[2]; }
      o.label = { text, label: lab, tail, cut, size, pad: p, placed: found !== null, slot: found ? found[0] : null,
        box: found ? found[1] : null, busy: lb };
      if (found !== null) {
        obst.push([found[1], sp]);
        texts.push([found[1], sp]);
        const seg = A.leader(mk, found[1]);
        if (seg !== null && segLen(seg) >= L.min_leader * k) { o.leader = seg; o.leader_len = segLen(seg); leads.push([seg, sp]); }
      }
    });
    return { id: shown, k, image: img, tag_box: ep.tag_box, caption_box: ep.caption_box, annotations: out };
  };
  H.annotations = A;
})();

Stage.template({
  name: "history_evidence",   // label, fields, example: see schema.json
  build(s, A) {
    const H = Stage.history;
    const W = A.W, Hh = A.H;
    const fail = (msg) => {
      const box = A.el("div", "abs", A.root, { left: 80, top: 80, right: 80, padding: "28px 32px", background: "#2a1d1d", color: "#ffd9d0", fontSize: "30px", lineHeight: 1.35, borderRadius: "12px", direction: "ltr", textAlign: "left" });
      box.textContent = "history_evidence: " + msg;
      if (window.console) console.error("history_evidence: " + msg);
    };
    if (!H || !H.evidence) { fail("Stage.history / its evidence engine is not loaded (stage/history-core.js, history-contract.js)"); return; }
    const E = H.evidence;
    const col = (tok) => H.color(tok) || H.color("atlasInk");
    const FONT = '"Inter", "Vazirmatn", sans-serif'; // bundled fonts only (khordegir/fonts)
    const ev = E.record(s);
    if (!ev) { fail("evidence_view.show names no evidence record of this slide"); return; }
    const found = H.asset(String(ev.asset_ref || ""));
    if (found.error) { fail(found.error); return; }
    let p;
    try { p = E.plan(s, found.asset, W, Hh); } catch (err) { fail(String(err && err.message || err)); return; }
    const k = p.k;
    const px = (v) => (+v).toFixed(2) + "px";

    /* ---- paper + seeded grain (same rule as the other history templates) */
    const frame = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden", background: col("atlasPaper") });
    const r = H.doc ? H.doc.frameRng(s) : H.rng(s, "paper");   // Phase 5.3: project-seeded with a doc_transition
    const NS = "http://www.w3.org/2000/svg";
    const grain = document.createElementNS(NS, "svg");
    grain.setAttribute("viewBox", `0 0 ${W} ${Hh}`); grain.setAttribute("width", W); grain.setAttribute("height", Hh);
    Object.assign(grain.style, { position: "absolute", left: "0px", top: "0px" });
    for (let i = 0; i < 70; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (r() * W).toFixed(2)); c.setAttribute("cy", (r() * Hh).toFixed(2));
      c.setAttribute("r", (0.8 + r() * 1.6).toFixed(2)); c.setAttribute("fill", col("atlasInkSoft"));
      c.setAttribute("opacity", (0.08 + r() * 0.12).toFixed(3));
      grain.appendChild(c);
    }
    frame.appendChild(grain);

    /* ---- the image group: mount, image, neatline and the provenance tag (one opacity) */
    const [ix, iy, iw, ih] = p.image;
    const group = A.el("div", "abs", A.root, { left: 0, top: 0, width: W, height: Hh, opacity: 0 });
    group.setAttribute("data-evidence", String(p.id));
    A.el("div", "abs", group, { left: px(ix - 12 * k), top: px(iy - 12 * k), width: px(iw + 24 * k), height: px(ih + 24 * k),
      background: col("atlasPaperLight"), boxShadow: `${px(6 * k)} ${px(6 * k)} 0 ${col("atlasPaperDeep")}` });
    const img = A.el("img", "abs", group, { left: px(ix), top: px(iy), width: px(iw), height: px(ih) });
    img.alt = String(ev.label || "");
    img.decoding = "sync";
    img.src = found.url;
    Stage._imgs.push(img); // core waits for decode before the first frame
    A.el("div", "abs", group, { left: px(ix), top: px(iy), width: px(iw), height: px(ih), boxSizing: "border-box",
      border: `${px(2 * k)} solid ${col("atlasInk")}` });
    if (p.tag) {
      const [tx, ty, tW, tH] = p.tag_box;
      const t = p.tag;
      const tagEl = A.el("div", "abs", group, { left: px(tx), top: px(ty), width: px(tW), height: px(tH), boxSizing: "border-box",
        padding: `${px(H.contract.evidence.layout.tag_pad_y * k)} ${px(H.contract.evidence.layout.tag_pad_x * k)}`, background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `${px(H.contract.evidence.layout.border * k)} ${t.dashed ? "dashed" : "solid"} ${col(t.color)}`, whiteSpace: "nowrap" });
      tagEl.setAttribute("data-provenance", String(p.status));
      const w1 = A.el("div", "", tagEl, { fontFamily: FONT, fontWeight: 600, fontSize: px(t.size), lineHeight: 1.2,
        letterSpacing: (t.ls * t.size).toFixed(2) + "px", color: col(t.color) });
      w1.textContent = t.word;
      if (t.note) {
        const w2 = A.el("div", "", tagEl, { fontFamily: FONT, fontWeight: 400, fontSize: px(t.note_size), lineHeight: 1.25, color: col("atlasInkSoft") });
        w2.textContent = t.note;
      }
    }

    /* ---- Phase 5.2 annotations: marks, leaders, labels, strips and detail insets, inside the image group (they fade
       with the image) and UNDER the provenance tag. Nothing is created when the slide has no annotations. */
    const AN = H.annotations;
    let annApply = null;
    if (AN && AN.items(s).length) {
      const ap = AN.plan(s, found.asset, W, Hh);
      const ACL = H.contract.annotations.layout;
      const layer = A.el("div", "abs", null, { left: 0, top: 0, width: W, height: Hh });
      layer.setAttribute("data-annotations", String(ap.id));
      const tagNode = group.querySelector("[data-provenance]");
      if (tagNode) group.insertBefore(layer, tagNode); else group.appendChild(layer);
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${Hh}`); svg.setAttribute("width", W); svg.setAttribute("height", Hh);
      Object.assign(svg.style, { position: "absolute", left: "0px", top: "0px", overflow: "visible" });
      layer.appendChild(svg);
      const f2 = (v) => (+v).toFixed(2);
      const sv = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const kk in attrs) e.setAttribute(kk, attrs[kk]); (parent || svg).appendChild(e); return e; };
      const sw = ACL.stroke * k;
      const parts = [];
      ap.annotations.forEach((o) => {
        const mk = o.mark;
        if (!mk) return;
        if (o.label && !o.label.placed) return;     // a mark is never on screen without its label
        if (o.inset && !o.inset.placed) return;
        const c = col(o.color);
        const g = sv("g", { "data-annotation": o.id, "data-reading": o.reading });
        const dash = o.dashed ? `${f2(ACL.dash * k)} ${f2(ACL.dash_gap * k)}` : null;
        let shape = null, fillEl = null;
        if (mk.kind === "point") {
          shape = sv("circle", { cx: f2(mk.cx), cy: f2(mk.cy), r: f2(mk.r), fill: c, stroke: col("atlasPaperLight"), "stroke-width": f2(sw) }, g);
        } else if (mk.kind === "circle") {
          shape = sv("circle", { cx: f2(mk.cx), cy: f2(mk.cy), r: f2(mk.r), fill: c, "fill-opacity": "0", stroke: c, "stroke-width": f2(sw) }, g);
          fillEl = shape;
        } else if (mk.kind === "underline") {
          shape = sv("line", { x1: f2(mk.x1), y1: f2(mk.y), x2: f2(mk.x2), y2: f2(mk.y), stroke: c, "stroke-width": f2(sw), "stroke-linecap": "round" }, g);
        } else if (mk.kind === "polygon") {
          shape = sv("polygon", { points: mk.pts.map((q) => f2(q[0]) + "," + f2(q[1])).join(" "), fill: c, "fill-opacity": "0", stroke: c, "stroke-width": f2(sw), "stroke-linejoin": "round" }, g);
          fillEl = shape;
        } else {   // box, detail
          shape = sv("rect", { x: f2(mk.x), y: f2(mk.y), width: f2(mk.w), height: f2(mk.h), fill: c, "fill-opacity": "0", stroke: c, "stroke-width": f2(sw) }, g);
          fillEl = mk.kind === "box" ? shape : null;
        }
        if (dash && mk.kind !== "point") shape.setAttribute("stroke-dasharray", dash);
        else if (mk.kind !== "point") shape.setAttribute("stroke-dasharray", `${f2(mk.perimeter)} ${f2(mk.perimeter)}`);
        let lead = null;
        if (o.leader) {
          const [x1, y1, x2, y2] = o.leader;
          lead = sv("line", { x1: f2(x1), y1: f2(y1), x2: f2(x2), y2: f2(y2), stroke: c, "stroke-width": f2(sw * 0.7),
            "stroke-dasharray": dash || `${f2(o.leader_len)} ${f2(o.leader_len)}` }, g);
        }
        let labEl = null;
        if (o.label && o.label.placed) {
          const [lx, ly, lw, lh] = o.label.box;
          const bd = ACL.label_border * k;
          labEl = A.el("div", "abs", layer, { left: px(lx), top: px(ly), width: px(lw), height: px(lh), boxSizing: "border-box",
            padding: `${px(o.label.pad - bd)} ${px(o.label.pad - bd)}`, background: col("atlasPaperLight"),
            border: `${px(bd)} ${o.dashed ? "dashed" : "solid"} ${c}`, whiteSpace: "nowrap", direction: "ltr", textAlign: "left",
            fontFamily: FONT, fontWeight: 400, fontSize: px(o.label.size), lineHeight: ACL.label_line, color: col("atlasInk"), opacity: 0 });
          labEl.setAttribute("data-annotation-label", o.id);
          const s1 = A.el("span", "", labEl, {}); s1.textContent = o.label.label;
          if (o.label.tail) { const s2 = A.el("span", "", labEl, { color: col("atlasRust") }); s2.textContent = o.label.tail; }
        }
        let insEl = null;
        if (o.inset && o.inset.placed) {
          const [bx, by, bw, bh] = o.inset.box;
          const z = o.inset.zoom;
          const bd = ACL.inset_border * k;
          insEl = A.el("div", "abs", layer, { left: px(bx), top: px(by), width: px(bw), height: px(bh), boxSizing: "border-box",
            background: col("atlasPaperLight"), border: `${px(bd)} ${o.dashed ? "dashed" : "solid"} ${c}`, overflow: "hidden", opacity: 0 });
          insEl.setAttribute("data-annotation-inset", o.id);
          const [sx, sy] = o.inset.src;
          const clip = A.el("div", "abs", insEl, { left: 0, top: 0, width: px(bw - 2 * bd), height: px(bh - 2 * bd - o.inset.band), overflow: "hidden" });
          const im2 = A.el("img", "abs", clip, { left: px(-(sx - ix) * z), top: px(-(sy - iy) * z), width: px(iw * z), height: px(ih * z), maxWidth: "none" });
          im2.alt = ""; im2.decoding = "sync"; im2.src = found.url; Stage._imgs.push(im2);
          const band = A.el("div", "abs", insEl, { left: 0, right: 0, bottom: 0, height: px(o.inset.band), boxSizing: "border-box",
            padding: `${px(ACL.inset_pad * k)} ${px(ACL.inset_pad * k)}`, whiteSpace: "nowrap", direction: "ltr", textAlign: "left",
            fontFamily: FONT, fontWeight: 400, fontSize: px(o.inset.text_size), lineHeight: 1.25, color: col("atlasInk"), background: col("atlasPaperLight") });
          band.setAttribute("data-inset-band", o.id);
          const b1 = A.el("div", "", band, {}); b1.textContent = o.inset.text;
          if (o.inset.note) { const b2 = A.el("div", "", band, { color: col("atlasRust") }); b2.textContent = o.inset.note; }
        }
        let stripEl = null;
        if (o.strip) {
          const [sx, sy, sww, shh] = o.strip.box;
          stripEl = A.el("div", "abs", layer, { left: px(sx), top: px(sy), width: px(sww), height: px(shh), boxSizing: "border-box",
            padding: px(ACL.strip_pad * k), background: col("atlasPaperLight"), border: `${px(ACL.strip_border * k)} solid ${c}`,
            whiteSpace: "nowrap", direction: "ltr", textAlign: "left", opacity: 0 });
          stripEl.setAttribute("data-annotation-strip", o.id);
          o.strip.lines.forEach((ln) => {
            const el = A.el("div", "", stripEl, { fontFamily: FONT, fontWeight: ln.weight, fontSize: px(ln.size), lineHeight: ACL.strip_line,
              color: col(ln.role === "credit" ? "atlasInkSoft" : "atlasInk") });
            el.textContent = ln.text;
          });
        }
        parts.push({ o, g, shape, fillEl, lead, labEl, insEl, stripEl });
      });
      annApply = (time) => {
        // (the whole slide box, this layer included, is re-inserted every frame by apply() below)
        const st = {};
        parts.forEach((q) => {
          const pr = AN.progress(q.o.window, time);
          const em = H.ease("soft_out", pr.mark), el = H.ease("soft_out", pr.label), vis = 1 - H.ease("soft_out", pr.hide);
          q.g.setAttribute("opacity", (vis * (q.o.mark.kind === "point" || q.o.dashed ? em : 1)).toFixed(4));
          if (q.o.mark.kind !== "point" && !q.o.dashed) q.shape.setAttribute("stroke-dashoffset", f2(q.o.mark.perimeter * (1 - em)));
          if (q.fillEl) q.fillEl.setAttribute("fill-opacity", (ACL.fill_alpha * em).toFixed(4));
          if (q.lead) {
            if (q.o.dashed) q.lead.setAttribute("opacity", el.toFixed(4));
            else q.lead.setAttribute("stroke-dashoffset", f2(q.o.leader_len * (1 - el)));
          }
          const a2 = (el * vis).toFixed(4);
          if (q.labEl) q.labEl.style.opacity = a2;
          if (q.insEl) q.insEl.style.opacity = a2;
          if (q.stripEl) q.stripEl.style.opacity = a2;
          st[q.o.id] = { mark: em * vis, label: el * vis };
        });
        Stage._historyAnnotations = st;
      };
    }

    /* ---- caption card */
    let cap = null;
    if (p.caption_box) {
      const [cx, cy, cw, ch] = p.caption_box;
      cap = A.el("div", "abs", A.root, { left: px(cx), top: px(cy), width: px(cw), height: px(ch), boxSizing: "border-box",
        padding: px(H.contract.evidence.layout.cap_pad * k), background: col("atlasPaperLight"), border: `${px(H.contract.evidence.layout.border * k)} solid ${col("atlasInk")}`,
        direction: "ltr", textAlign: "left", opacity: 0, whiteSpace: "nowrap" });
      cap.setAttribute("data-evidence-caption", String(p.id));
      p.lines.forEach((ln) => {
        const el = A.el("div", "", cap, { fontFamily: FONT, fontWeight: ln.weight, fontSize: px(ln.size), lineHeight: 1.3,
          color: col(ln.role === "title" ? "atlasInk" : "atlasInkSoft") });   // upright: the measured metrics are upright
        el.textContent = ln.text;
      });
    }

    /* ---- time: the image group (with its tag) fades in, then the caption; both hold to the end */
    const fade = p.fade_s;
    const ease = (q) => H.ease("soft_out", q);
    const apply = (time) => {
      // re-insert the paper, the image group (with its annotation layer and tag) and the caption every frame: each
      // frame then gets new layout objects / paint clients and is rasterised like a first, cold frame, so its PNG is a
      // pure function of the seek time (a 5.2 frame at 16:9 gave a different PNG after seeking the 20 frames before
      // it; the same cure as history_map's map box, fix/history-network-determinism)
      for (const n of [frame, group, cap]) {
        if (!n || !n.parentNode) continue;
        const par = n.parentNode, nx = n.nextSibling;
        par.removeChild(n);
        par.insertBefore(n, nx);
      }
      const a = ease(Math.min(1, Math.max(0, (time - 0.1) / fade)));
      const c = ease(Math.min(1, Math.max(0, (time - 0.1 - fade * 0.5) / fade)));
      group.style.opacity = a.toFixed(4);
      if (cap) cap.style.opacity = c.toFixed(4);
      Stage._historyEvidence = { id: p.id, status: p.status, image: a, caption: c, tag: p.tag ? p.tag.word : null };
      if (annApply) annApply(time);
    };
    Stage.tl.to({ _ev: 0 }, { _ev: 1, duration: 0.1 + fade * 1.5, ease: "none" }, 0);
    apply(0);
    Stage.onSeek(apply);
    if (H.doc) H.doc.mount(s, A, W, Hh);   // Phase 5.3 doc_transition: document paper + content wrapper
  },
});
