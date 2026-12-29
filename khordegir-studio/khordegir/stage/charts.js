/* Chart plug-ins for the stage. Each chart: Stage.charts.<type>(A, parentBox, spec, t0) draws inside parentBox
   (a positioned div with fixed width/height). Uses deterministic counters and real GSAP 3 timeline APIs.
   Rule: bars and lines never move after they have entered. */
(function () {
  "use strict";
  const S = window.Stage;
  const C = S.charts = {};

  function niceStep(span, n = 4) {
    if (span <= 0) return 1;
    const raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    for (const m of [1, 2, 2.5, 5, 10]) if (raw <= m * mag) return m * mag;
    return 10 * mag;
  }
  function niceMax(v) {
    if (v <= 0) return 1;
    const st = niceStep(v * 1.08);
    return Math.ceil(v * 1.08 / st) * st;
  }

  function items(spec) {
    let d = spec.data || spec.series || [];
    if (!Array.isArray(d)) d = Object.entries(d).map(([label, value]) => ({ label, value }));
    d = d.map((x) => Array.isArray(x) ? { label: x[0], value: x[1] } : Object.assign({}, x));
    const ser = (S.theme.colors && S.theme.colors.series) || [S.theme.colors.accent, S.theme.colors.danger, S.theme.colors.muted];
    d.forEach((x, i) => {
      x.v = S.toNum(x.value); x.dec = x.decimals ?? S.decOf(x.value);
      if (!x.color) {
        if (spec.highlight != null && spec.highlight !== "") {
          x.color = (spec.highlight == i || String(spec.highlight) === String(x.label)) ? "accent" : "#5A5A5A";
        } else if (spec.colors) {
          x.color = spec.colors[i % spec.colors.length];
        } else {
          x.color = ser[i % ser.length];
        }
      }
    });
    return d;
  }

  function activePreset(spec) {
    return (spec && spec.preset) || (S.fx && S.fx.cur && S.fx.cur.preset) || "classic";
  }
  function isLivelyPreset(spec) {
    return activePreset(spec) !== "classic";
  }

  /* ------------------------------------------------------------ bar (vertical) */
  C.bar = function (A, box, spec, t0 = 0) {
    if ((spec.orientation || "").startsWith("h")) return C.hbar(A, box, spec, t0);
    const M = S.theme.motion, its = items(spec), n = its.length || 1;
    const preset = activePreset(spec);
    const lively = preset !== "classic";
    const W = box.clientWidth || 1200, H = box.clientHeight || 640;
    const pre = spec.prefix || "", suf = spec.suffix || "";
    const axis = spec.axis !== false;
    const vsize = spec.value_size || (S.theme.type.value ? S.theme.type.value.size : 64);
    const vmin = Math.min(0, ...its.map((d) => d.v));
    const vmax = spec.ymax != null ? S.toNum(spec.ymax) : niceMax(Math.max(...its.map((d) => d.v), 1e-9));
    const step = spec.ystep ? S.toNum(spec.ystep) : niceStep(vmax - vmin);
    const axW = axis ? 110 : 0;
    const slot = (W - axW) / n;
    const order = spec.order === "rtl" ? its.map((_, i) => n - 1 - i) : its.map((_, i) => i);
    const labs = order.map((i) => A.text(box, its[i].label, "label", "abs", {
      width: slot * 0.92, textAlign: "center", color: S.color(its[i].label_color || "text"),
    }));
    const labH = Math.max(0, ...labs.map((l) => l.offsetHeight)) + 24;
    const valH = vsize * 1.3 + 8;
    const py0 = valH, py1 = H - labH, px0 = axW, px1 = W;
    const Y = (v) => py0 + (vmax - v) / ((vmax - vmin) || 1) * (py1 - py0);
    const grid = A.el("div", "abs", box, { left: 0, top: 0, width: W, height: H });
    const axM = M.axes || { delay: 0, dur: 0.34, ease: "vox" };
    if (axis) {
      for (let v = vmin; v <= vmax + 1e-9; v += step) {
        const y = Y(v);
        if (Math.abs(v) > 1e-9) {
          A.el("div", "abs", grid, { left: px0, top: y, width: px1 - px0, height: 0, borderTop: `2px dashed ${S.theme.colors.grid}` });
        }
        A.text(grid, S.fmt(v, S.decOf(step)) + suf, "axis", "abs", {
          right: W - px0 + 18, top: y - 18, color: S.theme.colors.muted, whiteSpace: "nowrap",
        });
      }
    }
    const baseLine = A.el("div", "abs", grid, {
      left: px0, top: Y(0) - 1.5, width: px1 - px0, height: 3,
      background: S.theme.colors.axis, transformOrigin: "100% 50%",
    });
    S.tl.from(grid, { opacity: 0, duration: axM.dur, ease: S.ease(axM.ease), immediateRender: true }, t0 + axM.delay);
    if (lively) {
      S.tl.from(baseLine, { scaleX: 0, duration: 0.45, ease: S.ease("vox"), immediateRender: true }, t0 + axM.delay);
    }

    const barM = M.bar || { delay: 0.25, dur: 0.68, stagger: 0.08, ease: "vox" };
    const barEase = preset === "elastic-rise" ? "spring"
      : preset === "surge-bars" ? "power4"
      : preset === "editorial-bars" || preset === "cascade-grid" ? "vox"
      : preset === "minimal-bars" ? "fluid"
      : (lively ? "vox" : barM.ease);
    const barStagger = preset === "cascade-grid" ? barM.stagger * 1.25 : preset === "minimal-bars" ? barM.stagger * 0.7 : barM.stagger;
    const barDur = preset === "minimal-bars" ? barM.dur * 0.85 : barM.dur;
    const bw = Math.min(spec.bar_width || 250, slot * 0.56);

    order.forEach((i, k) => {
      const d = its[i];
      const cx = px0 + slot * (k + 0.5);
      const t = t0 + barM.delay + k * barStagger;
      const neg = d.v < 0;
      const top = Y(Math.max(d.v, 0)), bot = Y(Math.min(d.v, 0));
      const baseCol = S.color(d.color);
      const barBg = lively
        ? `linear-gradient(${neg ? "0deg" : "180deg"}, ${baseCol} 0%, ${baseCol} 78%, color-mix(in srgb, ${baseCol} 76%, #000 24%) 100%)`
        : baseCol;
      const bar = A.el("div", "abs bar", box, {
        left: cx - bw / 2, top, width: bw, height: Math.max(3, bot - top),
        background: barBg,
        borderRadius: neg ? "0 0 10px 10px" : "10px 10px 0 0",
        transformOrigin: neg ? "50% 0%" : "50% 100%",
        overflow: "hidden",
      });
      if (lively) {
        A.el("div", "abs", bar, {
          left: 0, right: 0, [neg ? "bottom" : "top"]: 0, height: "4px",
          background: "rgba(255,255,255,0.28)", pointerEvents: "none",
        });
      }
      if ((preset === "pulse-highlight" || lively) && (d.color === "accent" || spec.highlight == i || String(spec.highlight) === String(d.label))) {
        bar.style.boxShadow = `0 12px 34px rgba(255, 214, 0, ${preset === "pulse-highlight" ? "0.24" : "0.14"})`;
      }
      S.tl.from(bar, { scaleY: 0, duration: barDur, ease: S.ease(barEase), immediateRender: true }, t);
      if (S.fx) S.fx.cue(t + barDur * 0.88, "bar", String(d.label));

      const vc = d.value_color || (d.color === "#5A5A5A" ? "muted" : d.color);
      if (spec.show_values !== false) {
        const v = A.el("div", "abs t-value", box, {
          left: cx - slot / 2, width: slot, textAlign: "center", color: S.color(vc), fontSize: vsize,
        });
        if (d.display != null) {
          v.innerHTML = S.rich(d.display);
          v.style.fontSize = (spec.display_size || 40) + "px";
        } else {
          A.count(v, { to: d.v, decimals: d.dec, prefix: d.prefix ?? pre, suffix: d.suffix ?? suf, at: t, dur: Math.max(0.55, barDur * 0.95), enter: false });
        }
        const h = v.offsetHeight;
        v.style.top = (neg ? (d.display != null ? Y(0) - h - 8 : bot + 8) : top - h - 6) + "px";
        v.style.display = "flex"; v.style.justifyContent = "center";
        S.tl.from(v, { opacity: 0, y: neg ? -8 : 10, duration: 0.42, ease: S.ease("vox"), immediateRender: true }, t + 0.06);
      }
      const l = labs[k];
      l.style.left = (cx - slot * 0.46) + "px";
      l.style.top = (H - labH + 16) + "px";
      A.enter(l, "body", 0, 0, { at: t + 0.08, x: 0, y: 10 });
    });
  };

  /* ------------------------------------------------------------ bar (horizontal, RTL) */
  C.hbar = function (A, box, spec, t0 = 0) {
    const M = S.theme.motion, its = items(spec), n = its.length || 1;
    const preset = activePreset(spec);
    const lively = preset !== "classic";
    const W = box.clientWidth || 1200, H = box.clientHeight || 640;
    const pre = spec.prefix || "", suf = spec.suffix || "";
    const labs = its.map((d) => A.text(box, d.label, "label", "abs", { whiteSpace: "nowrap" }));
    const labW = Math.min(W * 0.36, Math.max(...labs.map((l) => l.offsetWidth)) + 30);
    const vsize = spec.value_size || 52;
    const px1 = W - labW, px0 = vsize * 3.4;
    const vmax = spec.ymax != null ? S.toNum(spec.ymax) : Math.max(...its.map((d) => d.v), 1e-9);
    const row = H / n, bh = Math.min(spec.bar_width || 90, row * 0.58);
    const axM = M.axes || { delay: 0, dur: 0.34 };
    const barM = M.bar || { delay: 0.25, dur: 0.68, stagger: 0.08, ease: "vox" };
    const barEase = preset === "elastic-rise" ? "spring" : (lively ? "vox" : barM.ease);
    const ax = A.el("div", "abs", box, {
      left: px1, top: 0, width: 3, height: H, background: S.theme.colors.axis, transformOrigin: "50% 0%",
    });
    S.tl.from(ax, { opacity: 0, scaleY: lively ? 0 : 1, duration: axM.dur + 0.1, ease: S.ease("vox"), immediateRender: true }, t0);
    its.forEach((d, i) => {
      const cy = row * (i + 0.5), t = t0 + barM.delay + i * barM.stagger;
      const bw = Math.max(3, d.v / (vmax || 1) * (px1 - px0));
      const baseCol = S.color(d.color);
      const bar = A.el("div", "abs bar", box, {
        left: px1 - bw, top: cy - bh / 2, width: bw, height: bh,
        background: lively ? `linear-gradient(270deg, ${baseCol} 0%, color-mix(in srgb, ${baseCol} 80%, #000 20%) 100%)` : baseCol,
        borderRadius: "10px 0 0 10px", transformOrigin: "100% 50%",
      });
      S.tl.from(bar, { scaleX: 0, duration: barM.dur, ease: S.ease(barEase), immediateRender: true }, t);
      const v = A.el("div", "abs t-value", box, {
        fontSize: vsize, color: S.color(d.color === "#5A5A5A" ? "muted" : d.color),
      });
      A.count(v, { to: d.v, decimals: d.dec, prefix: d.prefix ?? pre, suffix: d.suffix ?? suf, at: t, dur: Math.max(0.55, barM.dur * 0.95), enter: false });
      v.style.right = (W - (px1 - bw) + 16) + "px"; v.style.top = (cy - v.offsetHeight / 2) + "px";
      S.tl.from(v, { opacity: 0, x: 10, duration: 0.42, ease: S.ease("vox"), immediateRender: true }, t + 0.06);
      const l = labs[i]; l.style.right = "0px"; l.style.top = (cy - l.offsetHeight / 2) + "px";
      A.enter(l, "body", 0, 0, { at: t });
    });
  };

  /* ------------------------------------------------------------ line */
  function monotone(xs, ys, samples = 20) {
    const n = xs.length; if (n < 3) return xs.map((x, i) => [x, ys[i]]);
    const d = []; for (let i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / ((xs[i + 1] - xs[i]) || 1e-9));
    const m = [d[0]]; for (let i = 1; i < n - 1; i++) m.push(d[i - 1] * d[i] > 0 ? (d[i - 1] + d[i]) / 2 : 0); m.push(d[n - 2]);
    for (let i = 0; i < n - 1; i++) {
      if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; }
      const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
      if (s > 9) { const tau = 3 / Math.sqrt(s); m[i] = tau * a * d[i]; m[i + 1] = tau * b * d[i]; }
    }
    const out = [];
    for (let i = 0; i < n - 1; i++) {
      const h = xs[i + 1] - xs[i];
      for (let k = 0; k < samples; k++) {
        const t = k / samples, h00 = 2 * t ** 3 - 3 * t ** 2 + 1, h10 = t ** 3 - 2 * t ** 2 + t, h01 = -2 * t ** 3 + 3 * t ** 2, h11 = t ** 3 - t ** 2;
        out.push([xs[i] + t * h, h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]]);
      }
    }
    out.push([xs[n - 1], ys[n - 1]]);
    return out;
  }

  function catmullRom(pts, tension = 0.5, samples = 20) {
    const n = pts.length;
    if (n < 3) return pts.slice();
    const tc = Math.max(0, Math.min(1, Number(tension) || 0.5));
    const out = [];
    for (let i = 0; i < n - 1; i += 1) {
      const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(n - 1, i + 2)];
      for (let k = 0; k < samples; k += 1) {
        const s = k / samples, s2 = s * s, s3 = s2 * s;
        const m1x = tc * (p2[0] - p0[0]), m1y = tc * (p2[1] - p0[1]);
        const m2x = tc * (p3[0] - p1[0]), m2y = tc * (p3[1] - p1[1]);
        out.push([
          (2 * s3 - 3 * s2 + 1) * p1[0] + (s3 - 2 * s2 + s) * m1x + (-2 * s3 + 3 * s2) * p2[0] + (s3 - s2) * m2x,
          (2 * s3 - 3 * s2 + 1) * p1[1] + (s3 - 2 * s2 + s) * m1y + (-2 * s3 + 3 * s2) * p2[1] + (s3 - s2) * m2y,
        ]);
      }
    }
    out.push([...pts[n - 1]]);
    return out;
  }

  function stepCurve(pts) {
    if (pts.length < 2) return pts.slice();
    const out = [pts[0]];
    for (let i = 1; i < pts.length; i += 1) {
      out.push([pts[i][0], pts[i - 1][1]]);
      out.push(pts[i]);
    }
    return out;
  }

  C.line = function (A, box, spec, t0 = 0) {
    const M = S.theme.motion, col = S.theme.colors;
    const preset = activePreset(spec);
    const lively = preset !== "classic";
    const W = box.clientWidth || 1200, H = box.clientHeight || 640;
    const serCols = col.series || [col.accent, col.danger, col.muted];
    const ser = (spec.series || []).map((s, i) => {
      s = Object.assign({}, s);
      s.pts = s.points ? s.points.map((p) => [S.toNum(p[0]), S.toNum(p[1])]) : (s.values || []).map((v, j) => [j + 1, S.toNum(v)]);
      s.color = s.color || serCols[i % serCols.length];
      return s;
    });
    const X = spec.x || {}, Yc = spec.y || {};
    const allx = ser.flatMap((s) => s.pts.map((p) => p[0])), ally = ser.flatMap((s) => s.pts.map((p) => p[1]));
    const xmin = X.min != null ? S.toNum(X.min) : (allx.length ? Math.min(...allx) : 0);
    const xmax = X.max != null ? S.toNum(X.max) : (allx.length ? Math.max(...allx) : 10);
    const ymin = Yc.min != null ? S.toNum(Yc.min) : Math.min(0, ...(ally.length ? ally : [0]));
    const ymax = Yc.max != null ? S.toNum(Yc.max) : niceMax(ally.length ? Math.max(...ally) : 10);
    const ysuf = Yc.suffix || spec.suffix || "";
    let yt = Yc.ticks;
    if (!yt) { yt = []; const st = niceStep(ymax - ymin); for (let v = ymin; v <= ymax + 1e-9; v += st) yt.push(v); }
    yt = yt.map((t) => Array.isArray(t) ? [S.toNum(t[0]), t[1]] : [S.toNum(t), S.fmt(S.toNum(t), S.decOf(t)) + ysuf]);
    const ylabs = yt.map(([v, l]) => A.text(box, l, "axis", "abs", { color: col.muted, whiteSpace: "nowrap" }));
    const axW = Math.max(10, ...ylabs.map((e) => e.offsetWidth)) + 24;
    const ends = ser.map((s) => {
      let lab = s.name || "";
      if (s.end_value && s.pts.length) lab += (lab ? "  " : "") + S.fmt(s.pts[s.pts.length - 1][1], s.decimals || 0) + (s.suffix ?? ysuf);
      if (!lab) return null;
      return A.text(box, lab, "label", "abs", { color: S.color(s.color), whiteSpace: "nowrap", fontSize: s.label_size ? s.label_size + "px" : null });
    });
    const endW = Math.min(W * 0.32, Math.max(0, ...ends.filter(Boolean).map((e) => e.offsetWidth)) + 28);
    const topPad = (spec.vlines && spec.vlines.length) ? 56 : 18, xlH = 50 + (X.title ? 40 : 0);
    const px0 = axW, px1 = W - endW, py0 = topPad, py1 = H - xlH;
    const PX = (v) => px0 + (v - xmin) / ((xmax - xmin) || 1) * (px1 - px0);
    const PY = (v) => py1 - (v - ymin) / ((ymax - ymin) || 1) * (py1 - py0);
    const grid = A.el("div", "abs", box, { left: 0, top: 0, width: W, height: H });
    yt.forEach(([v], i) => {
      const y = PY(v), l = ylabs[i];
      grid.appendChild(l); l.style.right = (W - px0 + 14) + "px"; l.style.top = (y - l.offsetHeight / 2) + "px";
      if (spec.grid !== false && Math.abs(v - ymin) > 1e-9) {
        A.el("div", "abs", grid, { left: px0, top: y, width: px1 - px0, borderTop: `2px dashed ${col.grid}` });
      }
    });
    const xAx = A.el("div", "abs", grid, { left: px0, top: py1 - 1.5, width: px1 - px0, height: 3, background: col.axis, transformOrigin: "0% 50%" });
    const yAx = A.el("div", "abs", grid, { left: px0 - 1.5, top: py0 - 10, width: 3, height: py1 - py0 + 10, background: col.axis, transformOrigin: "50% 100%" });
    const xt = X.ticks || [...new Set(allx)].sort((a, b) => a - b).map((v) => [v, S.fmt(v)]);
    xt.forEach((t) => {
      const [v, lab] = Array.isArray(t) ? [S.toNum(t[0]), t[1]] : [S.toNum(t), S.fmt(S.toNum(t))];
      const e = A.text(grid, lab, "axis", "abs", { color: X.bright ? col.text : col.muted, whiteSpace: "nowrap" });
      e.style.left = (PX(v) - (e.offsetWidth || 40) / 2) + "px"; e.style.top = (py1 + 10) + "px";
    });
    if (X.title) {
      const e = A.text(grid, X.title, "axis", "abs", { color: col.muted });
      e.style.left = ((px0 + px1) / 2 - (e.offsetWidth || 60) / 2) + "px"; e.style.top = (py1 + 50) + "px";
    }
    const axM = M.axes || { delay: 0, dur: 0.34 };
    const lineM = M.line || { delay: 0.3, dur: 1.25, stagger: 0.16, ease: "fluid" };
    const lineEase = preset === "editorial-curve" ? "vox" : preset === "minimal-trace" ? "power2" : (lively ? "fluid" : lineM.ease);
    S.tl.from(grid, { opacity: 0, duration: axM.dur, ease: S.ease("vox"), immediateRender: true }, t0);
    if (preset === "split-axis" || lively) {
      S.tl.from(xAx, { scaleX: 0, duration: 0.48, ease: S.ease("vox"), immediateRender: true }, t0);
      S.tl.from(yAx, { scaleY: 0, duration: 0.48, ease: S.ease("vox"), immediateRender: true }, t0 + 0.06);
    }

    (spec.vlines || []).forEach((vl, j) => {
      const x = PX(S.toNum(vl.x)), t = t0 + 0.15 + j * 0.1;
      const ln = A.el("div", "abs", box, {
        left: x - 1.5, top: py0 - 4, width: 0, height: py1 - py0 + 4,
        borderLeft: `3px dashed ${S.color(vl.color || "muted")}`, transformOrigin: "50% 0%",
      });
      S.tl.from(ln, { scaleY: 0, duration: 0.5, ease: S.ease("vox"), immediateRender: true }, t);
      if (vl.label) {
        const e = A.text(box, vl.label, "label", "abs", {
          color: S.color(vl.color || "muted"), whiteSpace: "nowrap", fontSize: (vl.size || 28) + "px",
        });
        e.style.left = (x - (e.offsetWidth || 60) / 2) + "px"; e.style.top = (py0 - 16 - e.offsetHeight) + "px";
        A.enter(e, "body", 0, 0, { at: t + 0.12, x: 0, y: 8 });
      }
    });
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("width", W); svg.setAttribute("height", H);
    svg.style.position = "absolute"; svg.style.left = 0; svg.style.top = 0; svg.style.overflow = "visible";
    box.appendChild(svg);
    const defs = document.createElementNS(svgNS, "defs"); svg.appendChild(defs);

    ser.forEach((s, i) => {
      if (!s.pts.length) return;
      const xs = s.pts.map((p) => PX(p[0])), ys = s.pts.map((p) => PY(p[1]));
      const pxPts = xs.map((x, k) => [x, ys[k]]);
      const cMode = s.curveMode || spec.curveMode || ((spec.smooth === false || s.smooth === false) ? "linear" : "monotone");
      const tension = s.tension ?? spec.tension ?? 0.5;
      let path;
      if (cMode === "linear") path = pxPts;
      else if (cMode === "step") path = stepCurve(pxPts);
      else if (cMode === "smooth") path = catmullRom(pxPts, tension, 20);
      else path = monotone(xs, ys);

      S._clipSeq = (S._clipSeq || 0) + 1;
      const id = "clip" + i + "_" + S._clipSeq;
      const gradId = "grad" + i + "_" + S._clipSeq;
      const strokeCol = S.color(s.color);

      const cp = document.createElementNS(svgNS, "clipPath"); cp.id = id;
      const r = document.createElementNS(svgNS, "rect");
      r.setAttribute("x", Math.min(...xs) - 20); r.setAttribute("y", -50); r.setAttribute("height", H + 100); r.setAttribute("width", Math.max(...xs) - Math.min(...xs) + 40);
      cp.appendChild(r); defs.appendChild(cp);

      const lg = document.createElementNS(svgNS, "linearGradient");
      lg.setAttribute("id", gradId); lg.setAttribute("x1", "0%"); lg.setAttribute("y1", "0%"); lg.setAttribute("x2", "0%"); lg.setAttribute("y2", "100%");
      const st1 = document.createElementNS(svgNS, "stop");
      st1.setAttribute("offset", "0%"); st1.setAttribute("stop-color", strokeCol); st1.setAttribute("stop-opacity", lively ? "0.24" : "0.14");
      const st2 = document.createElementNS(svgNS, "stop");
      st2.setAttribute("offset", "100%"); st2.setAttribute("stop-color", strokeCol); st2.setAttribute("stop-opacity", "0");
      lg.appendChild(st1); lg.appendChild(st2); defs.appendChild(lg);

      const g = document.createElementNS(svgNS, "g"); g.setAttribute("clip-path", `url(#${id})`); svg.appendChild(g);
      const dStr = "M" + path.map((q) => q[0].toFixed(1) + " " + q[1].toFixed(1)).join(" L");

      // Soft gradient area fill beneath the curve (explicitly clipped along with stroke reveal)
      if (spec.fill !== false && s.fill !== false && path.length >= 2) {
        const area = document.createElementNS(svgNS, "path");
        const firstX = path[0][0].toFixed(1), lastPtX = path[path.length - 1][0].toFixed(1);
        area.setAttribute("d", `${dStr} L${lastPtX} ${py1.toFixed(1)} L${firstX} ${py1.toFixed(1)} Z`);
        area.setAttribute("fill", `url(#${gradId})`);
        g.appendChild(area);
      }

      if (preset === "glow-path") {
        const glowPath = document.createElementNS(svgNS, "path");
        glowPath.setAttribute("d", dStr);
        glowPath.setAttribute("fill", "none");
        glowPath.setAttribute("stroke", strokeCol);
        glowPath.setAttribute("stroke-width", (s.width || 7) * 2.4);
        glowPath.setAttribute("stroke-opacity", "0.2");
        glowPath.setAttribute("stroke-linecap", "round");
        glowPath.setAttribute("stroke-linejoin", "round");
        g.appendChild(glowPath);
      }

      const p = document.createElementNS(svgNS, "path");
      p.setAttribute("d", dStr);
      p.setAttribute("fill", "none"); p.setAttribute("stroke", strokeCol); p.setAttribute("stroke-width", s.width || 7);
      p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round");
      if (s.dashed) p.setAttribute("stroke-dasharray", `${(s.width || 7) * 2.6} ${(s.width || 7) * 2.2}`);
      g.appendChild(p);

      const t = t0 + lineM.delay + i * lineM.stagger;
      if (spec.markers || s.markers || preset === "marker-pop") {
        xs.forEach((x, k) => {
          const c = document.createElementNS(svgNS, "circle");
          c.setAttribute("cx", x); c.setAttribute("cy", ys[k]); c.setAttribute("r", (s.width || 7) * 1.3);
          c.setAttribute("fill", S.color(s.marker_color || "accent")); c.setAttribute("stroke", col.bg); c.setAttribute("stroke-width", 4);
          c.style.transformBox = "fill-box";
          c.style.transformOrigin = "50% 50%";
          g.appendChild(c);
          if (lively) {
            const frac = xs.length > 1 ? k / (xs.length - 1) : 0;
            S.tl.from(c, {
              opacity: 0, scale: 0.25, duration: 0.34,
              ease: preset === "marker-pop" ? "back.out(1.5)" : S.ease("vox"), immediateRender: true,
            }, t + frac * lineM.dur * 0.85);
          }
        });
      }

      // Deterministic leading tracer dot scrubbed cleanly via GSAP proxy + path.getPointAtLength
      if (lively && typeof p.getTotalLength === "function") {
        const totalLen = p.getTotalLength();
        if (totalLen > 1) {
          const tracer = document.createElementNS(svgNS, "circle");
          tracer.setAttribute("r", (s.width || 7) * 1.15);
          tracer.setAttribute("fill", "#FFFFFF");
          tracer.setAttribute("stroke", strokeCol);
          tracer.setAttribute("stroke-width", 4);
          svg.appendChild(tracer);
          const proxy = { p: 0 };
          const updateTracer = () => {
            const pt = p.getPointAtLength(Math.max(0, Math.min(1, proxy.p)) * totalLen);
            tracer.setAttribute("cx", pt.x.toFixed(1));
            tracer.setAttribute("cy", pt.y.toFixed(1));
          };
          updateTracer();
          S.tl.fromTo(tracer, { opacity: 0 }, { opacity: 1, duration: 0.14, immediateRender: true }, t);
          S.tl.to(proxy, { p: 1, duration: lineM.dur, ease: S.ease(lineEase), onUpdate: updateTracer }, t);
          S.tl.to(tracer, { opacity: 0, duration: 0.28, ease: "power2.out" }, t + lineM.dur);
        }
      }

      // Calm living pulse halo at the final point
      const lastX = xs[xs.length - 1], lastY = ys[ys.length - 1];
      const halo = document.createElementNS(svgNS, "circle");
      halo.setAttribute("cx", lastX); halo.setAttribute("cy", lastY); halo.setAttribute("r", 11);
      halo.setAttribute("fill", strokeCol); halo.setAttribute("opacity", "0.3");
      svg.appendChild(halo);
      S.tl.from(halo, { opacity: 0, duration: 0.34, immediateRender: true }, t + lineM.dur * 0.88);
      S.amb.fromTo(halo, { attr: { r: 8 }, opacity: 0.36 }, { attr: { r: 20 }, opacity: 0.06, duration: 3.6, ease: "sine.inOut", yoyo: true, repeat: 99 }, t + lineM.dur);

      const full = Math.max(...xs) - Math.min(...xs) + 40;
      S.tl.fromTo(r, { attr: { width: 0 } }, { attr: { width: full }, duration: lineM.dur, ease: S.ease(lineEase), immediateRender: true }, t);
      if (S.fx) S.fx.cue(t, "draw", s.name || "");
      const e = ends[i];
      if (e) {
        e.style.left = (xs[xs.length - 1] + 18) + "px";
        e.style.top = (ys[ys.length - 1] - e.offsetHeight / 2 + (s.label_dy || 0)) + "px";
        A.enter(e, "body", 0, 0, { at: t + lineM.dur * 0.8 });
      }
    });
    (spec.marks || []).forEach((mk, j) => {
      const e = A.text(box, mk.text, "value", "abs", { color: S.color(mk.color || "accent"), whiteSpace: "nowrap", fontSize: (mk.size || 44) + "px" });
      e.style.left = (PX(S.toNum(mk.x)) - (e.offsetWidth || 40) / 2 + (mk.dx || 0)) + "px";
      e.style.top = (PY(S.toNum(mk.y)) - e.offsetHeight - 14 + (mk.dy || 0)) + "px";
      A.enter(e, "badge", 0, 0, { at: t0 + lineM.delay + lineM.dur * 0.9 + j * 0.1 });
    });
  };

  /* ------------------------------------------------------------ counter (one big number + caption) */
  C.counter = function (A, box, spec, t0 = 0) {
    const lively = isLivelyPreset(spec);
    if (lively) {
      const aura = A.el("div", "abs", box, {
        left: "50%", top: "38%", width: "520px", height: "320px",
        transform: "translate(-50%, -50%)", borderRadius: "999px", pointerEvents: "none",
        background: `radial-gradient(circle, ${S.color(spec.color || "accent")}26 0%, transparent 70%)`,
      });
      S.tl.from(aura, { opacity: 0, scale: 0.72, duration: 0.75, ease: S.ease("fluid"), immediateRender: true }, t0 + 0.05);
    }
    const col = A.el("div", "col", box, {
      inset: 0, alignItems: spec.align === "right" ? "flex-start" : "center",
      textAlign: spec.align === "right" ? "right" : "center", gap: "10px",
    });
    const n = A.el("div", "t-number", col, {
      color: S.color(spec.color || "accent"),
      fontSize: (spec.size || S.theme.type.number.size) + "px",
    });
    A.count(n, { to: spec.value ?? spec.to, from: spec.from, prefix: spec.prefix, suffix: spec.suffix, decimals: spec.decimals, at: t0 + S.theme.motion.number.delay });
    if (lively) S.tl.from(n, { scale: 0.94, duration: 0.72, ease: S.ease("vox"), immediateRender: true }, t0 + S.theme.motion.number.delay);
    if (spec.caption) A.enter(A.text(col, spec.caption, "h1"), "title", 0, 0.25);
  };

  /* ------------------------------------------------------------ compare: before -> after (RTL: first on the right, arrow points left) */
  C.compare = function (A, box, spec, t0 = 0) {
    const steps = spec.steps || [spec.before || {}, spec.after || {}];
    const preset = activePreset(spec);
    const lively = preset !== "classic";
    const n = steps.length || 1, W = box.clientWidth || 1200, H = box.clientHeight || 600;
    const size = spec.size || (n === 2 ? 190 : 150);
    const arrowW = Math.min(200, W * 0.13), colW = (W - arrowW * (n - 1)) / n;
    const defs = n === 3 ? ["muted", "accent", "danger"] : ["muted", "accent"];
    const svgNS = "http://www.w3.org/2000/svg";

    steps.forEach((s, i) => {
      const right = i * (colW + arrowW);
      const c = A.el("div", "col", box, { right, width: colW, top: 0, height: H, alignItems: "center", textAlign: "center", gap: "6px" });
      const num = A.el("div", "t-number", c, { color: S.color(s.color || defs[i % defs.length]), fontSize: size + "px" });
      const t = t0 + 0.18 + i * (preset === "versus-clash" ? 0.34 : 0.5);
      A.count(num, { to: s.value, prefix: s.prefix ?? spec.prefix, suffix: s.suffix ?? spec.suffix, decimals: s.decimals, at: t, dur: 0.88 });
      if (lively) {
        const fromVars = preset === "versus-clash"
          ? { x: i === 0 ? 44 : -44, scale: 0.92, opacity: 0 }
          : preset === "mirror-flip"
            ? { scaleX: 0.78, opacity: 0 }
            : { y: 18, scale: 0.95, opacity: 0 };
        S.tl.from(num, {
          ...fromVars,
          duration: 0.65,
          ease: S.ease(preset === "pop-badges" ? "spring" : "vox"),
          immediateRender: true,
        }, t);
      }
      if (s.label) A.enter(A.text(c, s.label, "label", "", { maxWidth: colW * 0.95 + "px" }), "body", 0, 0, { at: t + 0.15 });
      if (i < n - 1) {
        const ar = A.el("div", "abs", box, { right: right + colW + 14, width: arrowW - 28, top: H / 2 - 40, height: 40 });
        const arSvg = document.createElementNS(svgNS, "svg");
        arSvg.setAttribute("viewBox", "0 0 100 40");
        arSvg.setAttribute("width", "100%");
        arSvg.setAttribute("height", "40");
        arSvg.setAttribute("preserveAspectRatio", "none");
        const arrColor = S.color(spec.arrow_color || (lively ? "accent" : "muted"));
        const shaft = A.svgEl(arSvg, "path", { d: "M100 20 H12", fill: "none", stroke: arrColor, "stroke-width": 7, "stroke-linecap": "round" });
        const head = A.svgEl(arSvg, "path", { d: "M26 4 L6 20 L26 36", fill: "none", stroke: arrColor, "stroke-width": 7, "stroke-linecap": "round", "stroke-linejoin": "round" });
        ar.appendChild(arSvg);
        const arrowAt = t + 0.35;
        A.draw(shaft, arrowAt, preset === "sweep-compare" ? 0.5 : 0.42, "vox");
        A.draw(head, arrowAt + 0.22, 0.28, "vox");
      }
    });
  };

  /* ------------------------------------------------------------ A7: Bar Race (seek-driven rank & value interpolation) */
  C.barRace = function (A, box, spec, t0 = 0) {
    const W = box.clientWidth || 1200, H = box.clientHeight || 620;
    const col = S.theme.colors || {};
    const serCols = col.series || [col.accent || "#FFD600", col.danger || "#E53935", "#38BDF8", "#22C55E", "#A78BFA", "#FB923C"];
    const frames = Array.isArray(spec.frames) && spec.frames.length ? spec.frames : [
      { period: "۱۴۰۰", values: { "ایران": 42, "ترکیه": 55, "امارات": 48, "عربستان": 50 } },
      { period: "۱۴۰۲", values: { "ایران": 64, "ترکیه": 68, "امارات": 74, "عربستان": 66 } },
      { period: "۱۴۰۴", values: { "ایران": 88, "ترکیه": 79, "امارات": 92, "عربستان": 84 } },
    ];
    const topN = Math.max(3, Math.min(8, Number(spec.top_n || spec.topN) || 6));
    const pre = spec.prefix || "", suf = spec.suffix || "";
    const dur = Number(spec.race_duration) || Math.max(2.6, frames.length * 1.15);
    const allNames = [];
    frames.forEach((fr) => {
      const vals = fr.values || fr.items || {};
      Object.keys(vals).forEach((k) => { if (!allNames.includes(k)) allNames.push(k); });
    });
    const colorMap = {};
    allNames.forEach((n, idx) => { colorMap[n] = (spec.colors && spec.colors[n]) || serCols[idx % serCols.length]; });

    // Period badge in corner
    const periodEl = A.el("div", "abs tnum", box, {
      left: 16, bottom: 10, fontSize: Math.min(92, Math.round(H * 0.16)) + "px",
      fontWeight: 900, color: col.accent || "#FFD600", opacity: 0.24, pointerEvents: "none", lineHeight: 1,
    });
    periodEl.textContent = String(frames[0].period || "");

    const rowH = Math.floor((H - 28) / topN);
    const barH = Math.max(26, Math.min(66, Math.round(rowH * 0.62)));
    const labW = Math.min(240, Math.round(W * 0.24));
    const valW = Math.min(150, Math.round(W * 0.14));
    const trackW = Math.max(140, W - labW - valW - 28);

    const rows = {};
    allNames.forEach((name) => {
      const row = A.el("div", "abs", box, {
        left: 0, right: 0, top: 0, height: rowH + "px",
        display: "flex", alignItems: "center", gap: "16px",
      });
      const lbl = A.el("div", "", row, {
        width: labW + "px", textAlign: "right", fontSize: Math.max(22, Math.min(30, Math.round(barH * 0.56))) + "px",
        fontWeight: 800, color: col.text || "#FFFFFF", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis",
      });
      lbl.textContent = name;
      const track = A.el("div", "", row, {
        position: "relative", flex: "1", height: barH + "px",
        background: col.isDark === false ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.06)",
        borderRadius: "10px", overflow: "hidden",
      });
      const fill = A.el("div", "bar", track, {
        position: "absolute", right: 0, top: 0, bottom: 0, width: "10%",
        background: S.color(colorMap[name]), borderRadius: "10px",
      });
      const val = A.el("div", "tnum", row, {
        width: valW + "px", textAlign: "left", fontSize: Math.max(22, Math.min(30, Math.round(barH * 0.56))) + "px",
        fontWeight: 800, color: S.color(colorMap[name]), direction: "ltr",
      });
      rows[name] = { row, fill, val };
    });

    const evalAt = (t) => {
      const u = dur > 0 ? Math.max(0, Math.min(1, (t - t0) / dur)) : 1;
      const fPos = u * Math.max(0, frames.length - 1);
      const i0 = Math.min(frames.length - 1, Math.floor(fPos));
      const i1 = Math.min(frames.length - 1, i0 + 1);
      const frac = fPos - i0;
      const smooth = frac * frac * (3 - 2 * frac);
      periodEl.textContent = String(frames[Math.round(fPos)].period || "");

      const ranked = allNames.map((name) => {
        const v0 = S.toNum((frames[i0].values || {})[name] ?? 0);
        const v1 = S.toNum((frames[i1].values || {})[name] ?? v0);
        return { name, v: v0 + (v1 - v0) * smooth };
      }).sort((a, b) => (b.v - a.v) || a.name.localeCompare(b.name));

      const vmax = Math.max(1e-6, ranked[0] ? ranked[0].v : 1);
      ranked.forEach((item, rankIdx) => {
        const r = rows[item.name];
        const visible = rankIdx < topN;
        r.row.style.opacity = visible ? "1" : "0";
        r.row.style.transform = `translate3d(0, ${Math.min(topN, rankIdx) * rowH}px, 0)`;
        const pct = Math.max(2, (item.v / vmax) * 100);
        r.fill.style.width = pct.toFixed(2) + "%";
        r.val.textContent = pre + S.fmt(item.v, spec.decimals ?? 0) + suf;
      });
    };

    evalAt(0);
    S.onSeek(evalAt);
    S.tl.to({ _r: 0 }, { _r: 1, duration: dur, ease: "none" }, t0);
  };

  /* ------------------------------------------------------------ A7: Pie / Donut Chart with stroke-dashoffset draw-on */
  C.donut = function (A, box, spec, t0 = 0) {
    const its = items(spec);
    if (!its.length) return;
    const W = box.clientWidth || 1200, H = box.clientHeight || 620;
    const col = S.theme.colors || {};
    const total = its.reduce((s, d) => s + Math.max(0, d.v), 0) || 1;
    const isPie = spec.pie === true || spec.thickness === 1;
    const vertical = W < H * 1.05;
    const chartSize = Math.min(vertical ? W * 0.72 : W * 0.48, vertical ? H * 0.52 : H * 0.88);
    const cx = chartSize / 2, cy = chartSize / 2;
    const strokeW = isPie ? chartSize * 0.44 : Math.max(28, chartSize * (Number(spec.thickness) || 0.19));
    const r = (chartSize - strokeW) / 2 - 8;
    const circ = 2 * Math.PI * r;

    const wrap = A.el("div", "abs", box, {
      inset: 0, display: "flex",
      flexDirection: vertical ? "column" : "row",
      alignItems: "center", justifyContent: "space-around", gap: "28px",
    });

    const ringBox = A.el("div", "", wrap, { position: "relative", width: chartSize + "px", height: chartSize + "px", flexShrink: 0 });
    const svg = A.svg(ringBox, 0, 0, chartSize, chartSize, `0 0 ${chartSize} ${chartSize}`);
    A.svgEl(svg, "circle", {
      cx, cy, r, fill: "none",
      stroke: col.isDark === false ? "rgba(0,0,0,0.08)" : "rgba(255,255,255,0.08)",
      "stroke-width": strokeW,
    });

    let accDeg = -90;
    const step = A.staggerStep ? A.staggerStep("editorial") : 0.08;
    its.forEach((d, idx) => {
      const share = Math.max(0, d.v) / total;
      const segLen = Math.max(2, share * circ - (its.length > 1 ? 5 : 0));
      const arc = A.svgEl(svg, "circle", {
        cx, cy, r, fill: "none",
        stroke: S.color(d.color),
        "stroke-width": strokeW,
        "stroke-linecap": "butt",
        "stroke-dasharray": `${segLen.toFixed(2)} ${circ.toFixed(2)}`,
        transform: `rotate(${accDeg.toFixed(2)} ${cx} ${cy})`,
      });
      accDeg += share * 360;
      const at = t0 + 0.15 + idx * step;
      S.tl.fromTo(arc, { strokeDashoffset: segLen }, { strokeDashoffset: 0, duration: A.dur ? A.dur("expressive") : 0.68, ease: S.ease("vox"), immediateRender: true }, at);
    });

    if (!isPie) {
      const center = A.el("div", "abs", ringBox, {
        inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center", padding: "24px",
      });
      const bigVal = A.el("div", "tnum", center, {
        fontSize: Math.max(38, Math.round(chartSize * 0.16)) + "px", fontWeight: 900, color: col.text || "#FFF", lineHeight: 1.05,
      });
      A.count(bigVal, { to: spec.center_value != null ? spec.center_value : total, prefix: spec.prefix || "", suffix: spec.suffix || "", at: t0 + 0.25, dur: 0.9 });
      if (spec.center_label) {
        A.text(center, spec.center_label, "caption", "", { color: col.muted, marginTop: "6px", fontSize: "24px" });
      }
    }

    // Legend
    const leg = A.el("div", "", wrap, {
      display: "flex", flexDirection: "column", gap: "16px", minWidth: vertical ? "82%" : "36%", maxWidth: vertical ? "92%" : "44%",
    });
    its.forEach((d, idx) => {
      const sharePct = (Math.max(0, d.v) / total) * 100;
      const item = A.el("div", "card", leg, {
        display: "flex", alignItems: "center", justifyContent: "space-between", gap: "14px",
        padding: "14px 20px",
      });
      const left = A.el("div", "", item, { display: "flex", alignItems: "center", gap: "12px" });
      A.el("div", "", left, { width: "16px", height: "16px", borderRadius: "5px", background: S.color(d.color), flexShrink: 0 });
      A.text(left, d.label, "body", "", { fontSize: "26px", fontWeight: 700 });
      const pctEl = A.el("div", "tnum", item, { fontSize: "26px", fontWeight: 800, color: S.color(d.color), direction: "ltr" });
      pctEl.textContent = S.fmt(sharePct, 1) + S.fa("٪");
      A.enter(item, "card", idx, 0.12);
    });
  };
  C.pie = function (A, box, spec, t0 = 0) {
    return C.donut(A, box, Object.assign({}, spec, { pie: true }), t0);
  };

  /* ------------------------------------------------------------ A7: Area Chart (line draw + smooth gradient area fill) */
  C.area = function (A, box, spec, t0 = 0) {
    return C.line(A, box, Object.assign({ fill: true, markers: true }, spec), t0);
  };

  /* ------------------------------------------------------------ A7: Scatter / Bubble Plot with optional trendline */
  C.scatter = function (A, box, spec, t0 = 0) {
    const W = box.clientWidth || 1200, H = box.clientHeight || 620;
    const col = S.theme.colors || {};
    const serCols = col.series || [col.accent || "#FFD600", col.danger || "#E53935", "#38BDF8", "#22C55E"];
    const pts = (spec.points || spec.data || []).map((p, i) => ({
      x: S.toNum(p.x ?? p[0] ?? i),
      y: S.toNum(p.y ?? p[1] ?? 0),
      r: Math.max(8, Math.min(34, Number(p.r || p.size) || 14)),
      label: p.label || "",
      color: p.color || serCols[i % serCols.length],
    }));
    if (!pts.length) return;
    const padL = 86, padR = 40, padT = 32, padB = 64;
    const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
    const xmin = spec.xmin != null ? S.toNum(spec.xmin) : Math.min(...xs) * 0.9;
    const xmax = spec.xmax != null ? S.toNum(spec.xmax) : Math.max(...xs) * 1.1 || 10;
    const ymin = spec.ymin != null ? S.toNum(spec.ymin) : Math.min(0, Math.min(...ys));
    const ymax = spec.ymax != null ? S.toNum(spec.ymax) : niceMax(Math.max(...ys, 1));
    const PX = (v) => padL + ((v - xmin) / ((xmax - xmin) || 1)) * (W - padL - padR);
    const PY = (v) => (H - padB) - ((v - ymin) / ((ymax - ymin) || 1)) * (H - padT - padB);

    const svg = A.svg(box, 0, 0, W, H, `0 0 ${W} ${H}`);
    // Grid & axes
    for (let g = 0; g <= 4; g += 1) {
      const gy = padT + (g / 4) * (H - padT - padB);
      A.svgEl(svg, "line", { x1: padL, y1: gy, x2: W - padR, y2: gy, stroke: col.grid || "rgba(255,255,255,0.12)", "stroke-dasharray": "6 6", "stroke-width": 1.5 });
    }
    const xAx = A.svgEl(svg, "line", { x1: padL, y1: H - padB, x2: W - padR, y2: H - padB, stroke: col.axis || "#888", "stroke-width": 2.5 });
    const yAx = A.svgEl(svg, "line", { x1: padL, y1: H - padB, x2: padL, y2: padT, stroke: col.axis || "#888", "stroke-width": 2.5 });
    A.drawPath(xAx, { at: t0, dur: "snappy", cue: false });
    A.drawPath(yAx, { at: t0 + 0.06, dur: "snappy", cue: false });

    // Optional linear regression trend line
    if (spec.trendline !== false && pts.length >= 2) {
      const mx = xs.reduce((a, b) => a + b, 0) / pts.length;
      const my = ys.reduce((a, b) => a + b, 0) / pts.length;
      let num = 0, den = 0;
      pts.forEach((p) => { num += (p.x - mx) * (p.y - my); den += (p.x - mx) * (p.x - mx); });
      const slope = den ? num / den : 0;
      const icpt = my - slope * mx;
      const trend = A.svgEl(svg, "line", {
        x1: PX(xmin).toFixed(1), y1: PY(slope * xmin + icpt).toFixed(1),
        x2: PX(xmax).toFixed(1), y2: PY(slope * xmax + icpt).toFixed(1),
        stroke: S.color("accent"), "stroke-width": 3, "stroke-dasharray": "10 8", opacity: 0.72,
      });
      A.drawPath(trend, { at: t0 + 0.45, dur: "expressive", cue: false });
    }

    const st = A.staggerStep ? A.staggerStep("grid") : 0.06;
    pts.forEach((p, idx) => {
      const cx = PX(p.x), cy = PY(p.y);
      const c = A.svgEl(svg, "circle", {
        cx: cx.toFixed(1), cy: cy.toFixed(1), r: p.r,
        fill: S.color(p.color), "fill-opacity": 0.84, stroke: col.bg || "#111", "stroke-width": 3,
      });
      S.tl.fromTo(c, { opacity: 0, scale: 0.2 }, { opacity: 1, scale: 1, duration: 0.42, ease: S.ease("spring"), immediateRender: true }, t0 + 0.22 + idx * st);
      if (p.label) {
        const lb = A.text(box, p.label, "caption", "abs", {
          left: (cx - 60) + "px", top: (cy - p.r - 32) + "px", width: "120px", textAlign: "center", fontSize: "20px", color: col.text,
        });
        A.enter(lb, "note", idx, 0.25);
      }
    });
  };

  /* ------------------------------------------------------------ A7: Offline Vector World/Region Choropleth Map */
  const CHOROPLETH_REGIONS = {
    north_america: { label: "آمریکای شمالی", cx: 215, cy: 195, d: "M85 110 L235 90 L330 145 L300 225 L235 280 L175 265 L125 215 Z" },
    south_america: { label: "آمریکای جنوبی", cx: 295, cy: 385, d: "M245 295 L325 305 L360 375 L315 475 L268 460 L248 365 Z" },
    europe:        { label: "اروپا",         cx: 520, cy: 160, d: "M455 115 L575 100 L600 175 L545 205 L465 195 L445 155 Z" },
    middle_east:   { label: "خاورمیانه",     cx: 600, cy: 245, d: "M550 205 L645 200 L665 265 L610 295 L555 270 Z" },
    africa:        { label: "آفریقا",        cx: 525, cy: 335, d: "M455 215 L560 220 L605 315 L555 445 L495 435 L445 315 Z" },
    asia:          { label: "آسیا",          cx: 745, cy: 195, d: "M615 100 L860 115 L895 215 L820 290 L670 275 L645 195 Z" },
    oceania:       { label: "اقیانوسیه",     cx: 825, cy: 390, d: "M755 340 L875 345 L895 425 L805 440 L750 400 Z" },
  };

  C.choropleth = function (A, box, spec, t0 = 0) {
    const W = box.clientWidth || 1200, H = box.clientHeight || 620;
    const col = S.theme.colors || {};
    const values = spec.regions || spec.values || { middle_east: 88, europe: 72, asia: 95, north_america: 64 };
    const nums = Object.values(values).map((v) => S.toNum(typeof v === "object" ? v.value : v));
    const vmax = Math.max(1, ...nums);
    const accent = S.color(spec.color || "accent");
    const baseFill = col.isDark === false ? "#D8DEE9" : "#252936";

    const svg = A.svg(box, 0, 0, W, H, "0 0 1000 540");
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");

    // Subtle longitude/latitude grid
    for (let x = 100; x <= 900; x += 100) {
      A.svgEl(svg, "line", { x1: x, y1: 40, x2: x, y2: 500, stroke: col.grid || "rgba(255,255,255,0.06)", "stroke-width": 1 });
    }
    for (let y = 90; y <= 450; y += 90) {
      A.svgEl(svg, "line", { x1: 40, y1: y, x2: 960, y2: y, stroke: col.grid || "rgba(255,255,255,0.06)", "stroke-width": 1 });
    }

    const keys = Object.keys(CHOROPLETH_REGIONS);
    const step = A.staggerStep ? A.staggerStep("grid") : 0.06;
    keys.forEach((rk, idx) => {
      const reg = CHOROPLETH_REGIONS[rk];
      const entry = values[rk];
      const hasVal = entry !== undefined && entry !== null;
      const valNum = hasVal ? S.toNum(typeof entry === "object" ? entry.value : entry) : 0;
      const ratio = hasVal ? Math.max(0.22, Math.min(1, valNum / vmax)) : 0;
      const poly = A.svgEl(svg, "path", {
        d: reg.d,
        fill: hasVal ? accent : baseFill,
        "fill-opacity": hasVal ? (0.28 + ratio * 0.68).toFixed(2) : "0.55",
        stroke: col.bg || "#121212",
        "stroke-width": 3,
        "stroke-linejoin": "round",
        "data-region": rk,
      });
      S.tl.fromTo(poly, { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.52, ease: S.ease("vox"), immediateRender: true }, t0 + 0.1 + idx * step);

      if (hasVal) {
        const pin = A.svgEl(svg, "circle", { cx: reg.cx, cy: reg.cy, r: 9, fill: "#FFFFFF", stroke: accent, "stroke-width": 4 });
        S.tl.fromTo(pin, { opacity: 0, scale: 0.2 }, { opacity: 1, scale: 1, duration: 0.4, ease: S.ease("spring"), immediateRender: true }, t0 + 0.35 + idx * step);
        const tag = A.svgEl(svg, "text", {
          x: reg.cx, y: reg.cy - 18, "text-anchor": "middle", fill: col.text || "#FFFFFF",
          "font-size": "21", "font-weight": "800",
        });
        const labelTxt = (typeof entry === "object" && entry.label) ? entry.label : reg.label;
        tag.textContent = `${labelTxt}: ${S.fmt(valNum, spec.decimals ?? 0)}${spec.suffix || ""}`;
        S.tl.fromTo(tag, { opacity: 0, y: 8 }, { opacity: 1, y: 0, duration: 0.4, ease: S.ease("vox"), immediateRender: true }, t0 + 0.42 + idx * step);
      }
    });
  };

  S.chart = function (A, box, spec, t0 = 0) {
    const f = C[spec.type || "bar"];
    if (!f) { A.text(box, "نمودار ناشناخته: " + spec.type, "body"); return; }
    f(A, box, spec, t0);
  };
})();

