/* data_reveal — bar / line chart reveal (viral-v2). Bars grow one by one with their values counting up (the
   highlighted bar in the accent, the rest slate), or the line draws with a glowing head, points pop with values
   and the area fills; a callout bubble with an arrow lands on the highlighted point on `callout_at`.
   Categories run in the reading direction (right → left in Persian). Deterministic, no chart library.
   Fields: kind (bar|line), labels*, values*, unit, title, eyebrow, highlight (1-based), note_text, note_at,
   max, decimals, source. Pure function of t. */
Stage.template({
  name: "data_reveal",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("data_reveal needs stage/viral-kit.js");
    const E = VK.EASE;
    const labels = (Array.isArray(s.labels) ? s.labels : String(s.labels || "").split(/\n|,/)).map((x) => String(x).trim()).filter(Boolean).slice(0, 12);
    const vals = (Array.isArray(s.values) ? s.values : String(s.values || "").split(/\n|,/)).map(VK.toNum).slice(0, labels.length);
    const X = VK.ctx(s, A, { texts: [s.title, ...labels], name: "data_reveal" });
    const kind = String(s.kind || "bar") === "line" ? "line" : "bar";
    const N = Math.max(1, Math.min(labels.length, vals.length));
    const dec = s.decimals != null ? Number(s.decimals) : Math.max(0, ...vals.map((v) => VK.decimalsOf(String(v))));
    const hi = Number(s.highlight) || (kind === "bar" ? vals.indexOf(Math.max(...vals)) + 1 : N);
    const unit = s.unit ? VK.digits(String(s.unit), X.dir) : "";
    VK.backdrop(X, null);
    const head = VK.div(X.root, { position: "absolute", top: "104px", [X.start]: "140px", [X.end]: "140px" });
    let eb = null, ttl = null;
    if (s.eyebrow) eb = VK.eyebrow(X, head, s.eyebrow);
    if (s.title) { ttl = VK.div(head, { marginTop: "12px", font: `900 ${X.fa ? 66 : 62}px/1.2 ${X.display}` }, "t-hero"); VK.rich(ttl, s.title); VK.fit(ttl, { maxW: 1640, min: 42 }); }
    // plot box
    const PX = 170, PY = 330, PW = 1580, PH = 580;
    const mx = Number(s.max) || Math.max(...vals.map((v) => Math.abs(v)), 1) * (s.note_text ? 1.38 : 1.12);
    const svg = VK.svg(X.root);
    const xAt = (i) => { const step = PW / N, c = PX + step * (i + 0.5); return X.fa ? 1920 - c : c; };
    const yAt = (v) => PY + PH - (PH * v) / mx;
    for (let g = 0; g <= 4; g += 1) VK.svgEl(svg, "line", { x1: PX, x2: PX + PW, y1: PY + (PH * g) / 4, y2: PY + (PH * g) / 4, stroke: g === 4 ? "rgba(255,255,255,.35)" : "rgba(255,255,255,.07)", "stroke-width": g === 4 ? 3 : 2 });
    const lbls = labels.slice(0, N).map((l, i) => { const e = VK.div(X.root, { position: "absolute", top: PY + PH + 20 + "px", left: xAt(i) - PW / N / 2 + "px", width: PW / N + "px", textAlign: "center", font: `${i + 1 === hi ? 800 : 600} ${N > 8 ? 24 : 30}px/1.2 ${X.font}`, color: i + 1 === hi ? X.accent : X.muted }); VK.rich(e, l); return e; });
    const valEls = [];
    const fmt = (v) => (X.fa ? "" : "") + VK.num(v, dec, X.dir) + unit;
    let bars = [], line = null, area = null, dots = [], headDot = null;
    if (kind === "bar") {
      const bw = Math.min(150, (PW / N) * 0.62);
      bars = vals.slice(0, N).map((v, i) => {
        const b = VK.div(X.root, { position: "absolute", left: xAt(i) - bw / 2 + "px", width: bw + "px", top: yAt(v) + "px", height: PY + PH - yAt(v) + "px", borderRadius: "14px 14px 4px 4px", transformOrigin: "50% 100%", transform: "scaleY(0)",
          background: i + 1 === hi ? `linear-gradient(180deg, ${X.accent}, ${X.accent}bb)` : "linear-gradient(180deg, rgba(148,163,184,.75), rgba(148,163,184,.35))", boxShadow: i + 1 === hi ? `0 0 50px ${X.accent}55` : "none" });
        const ve = VK.div(X.root, { position: "absolute", left: xAt(i) - 120 + "px", width: "240px", textAlign: "center", top: yAt(v) - 62 + "px", font: `900 ${i + 1 === hi ? 48 : 38}px/1 ${X.display}`, color: i + 1 === hi ? "#fff" : "rgba(248,250,252,.8)", direction: "ltr" });
        valEls.push(ve); return b;
      });
    } else {
      const pts = vals.slice(0, N).map((v, i) => [xAt(i), yAt(v)]);
      const d = pts.map((p, i) => `${i ? "L" : "M"} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
      const defs = VK.svgEl(svg, "defs", {});
      const gid = "vkArea" + VK.hash(d) % 1e6;
      const lg = VK.svgEl(defs, "linearGradient", { id: gid, x1: 0, y1: 0, x2: 0, y2: 1 });
      VK.svgEl(lg, "stop", { offset: "0", "stop-color": X.accent, "stop-opacity": ".35" }); VK.svgEl(lg, "stop", { offset: "1", "stop-color": X.accent, "stop-opacity": "0" });
      area = VK.svgEl(svg, "path", { d: `${d} L ${pts[pts.length - 1][0]} ${PY + PH} L ${pts[0][0]} ${PY + PH} Z`, fill: `url(#${gid})`, opacity: "0" });
      line = VK.path(svg, d, { stroke: X.accent, "stroke-width": 8 });
      line.style.filter = `drop-shadow(0 0 12px ${X.accent}88)`;
      dots = pts.map((p, i) => VK.svgEl(svg, "circle", { cx: p[0], cy: p[1], r: i + 1 === hi ? 16 : 10, fill: i + 1 === hi ? X.accent : "#0B0F17", stroke: X.accent, "stroke-width": 5, opacity: "0" }));
      headDot = VK.svgEl(svg, "circle", { cx: pts[0][0], cy: pts[0][1], r: 14, fill: "#fff", opacity: "0" });
      vals.slice(0, N).forEach((v, i) => { const ve = VK.div(X.root, { position: "absolute", left: xAt(i) - 120 + "px", width: "240px", textAlign: "center", top: yAt(v) - 70 + "px", font: `900 ${i + 1 === hi ? 46 : 32}px/1 ${X.display}`, color: i + 1 === hi ? "#fff" : "rgba(248,250,252,.75)", direction: "ltr" }); valEls.push(ve); });
      line.pts = pts;
    }
    // callout
    let call = null;
    if (s.note_text && hi >= 1 && hi <= N) {
      const cx = xAt(hi - 1), cy = yAt(vals[hi - 1]);
      const cTop = Math.max(250, cy - (kind === "bar" ? 250 : 210));
      call = VK.div(X.root, { position: "absolute", top: cTop + "px", left: VK.clamp(cx - 260, 60, 1920 - 580) + "px", width: "520px", textAlign: "center", boxSizing: "border-box", padding: "20px 28px", borderRadius: "20px", background: "#F8FAFC", color: "#0B0F17", font: `800 ${X.fa ? 36 : 34}px/1.35 ${X.font}`, boxShadow: "0 30px 70px rgba(0,0,0,.5)" });
      VK.rich(call, s.note_text);
      call.arrow = VK.path(svg, `M ${cx.toFixed(1)} ${(cTop + 82).toFixed(1)} L ${cx.toFixed(1)} ${(cy - (kind === "bar" ? 74 : 80)).toFixed(1)}`, { stroke: "#F8FAFC", "stroke-width": 5 });
    }
    const t0 = 0.6, step = Math.min(0.32, 2.2 / N);
    const tI = vals.slice(0, N).map((v, i) => t0 + i * step);
    const tDone = tI[N - 1] + 0.9;
    const tCall = Math.max(tDone, X.clock.t(s.note_at, 0, 0) || 0);
    if (kind === "bar") tI.forEach((t, i) => X.cue(t, i + 1 === hi ? "pop" : "click-mech", "bar")); else X.cue(t0, "sweep", "line draws");
    if (call) X.cue(tCall, "bubble", "callout");
    X.hold(Math.max(X.clock.end + 0.4, (call ? tCall : tDone) + 1.6));
    X.seek((t) => {
      if (eb) eb.update(t, 0.05);
      if (ttl) VK.rise(ttl, t, 0.12, { dist: 22 });
      svg.style.opacity = E.smooth((t - 0.3) / 0.4).toFixed(3);
      lbls.forEach((l, i) => VK.rise(l, t, 0.35 + i * 0.03, { dist: 12, dur: 0.4 }));
      if (kind === "bar") {
        bars.forEach((b, i) => {
          const u = VK.tw(t, tI[i], 0.75, i + 1 === hi ? "outBack" : "outQuint");
          b.style.transform = `scaleY(${Math.max(0, u).toFixed(4)})`;
          const ve = valEls[i];
          ve.style.opacity = E.smooth((t - tI[i] - 0.1) / 0.2).toFixed(3);
          ve.textContent = fmt(vals[i] * VK.clamp(VK.tw(t, tI[i], 0.75, "outQuint"), 0, 1));
          ve.style.transform = `translate3d(0,${((1 - VK.clamp(u, 0, 1)) * (PY + PH - yAt(vals[i]))).toFixed(1)}px,0)`;
        });
      } else {
        const u = VK.tw(t, t0, step * N + 0.6, "inOutCubic");
        line.draw(u);
        area.setAttribute("opacity", E.smooth((t - t0 - 0.3) / 0.8).toFixed(3));
        const P = line.pts, segs = P.length - 1;
        const pos = u * segs, k = Math.min(segs - 1, Math.floor(pos)), f = segs ? pos - k : 0;
        if (segs > 0) { headDot.setAttribute("cx", VK.lerp(P[k][0], P[k + 1][0], f).toFixed(1)); headDot.setAttribute("cy", VK.lerp(P[k][1], P[k + 1][1], f).toFixed(1)); }
        headDot.setAttribute("opacity", (u > 0 && u < 1 ? 1 : 0).toString());
        dots.forEach((d0, i) => { const on = segs ? i / segs <= u + 1e-6 : 1; const pu = on ? VK.tw(t, t0 + (step * N + 0.6) * (segs ? i / segs : 0), 0.35, "outBack") : 0; d0.setAttribute("opacity", on ? "1" : "0"); d0.setAttribute("transform", `translate(${P[i][0]} ${P[i][1]}) scale(${pu.toFixed(3)}) translate(${-P[i][0]} ${-P[i][1]})`); valEls[i].style.opacity = (on ? E.smooth(pu) : 0).toFixed(3); valEls[i].textContent = fmt(vals[i]); });
      }
      if (call) { const cu = VK.tw(t, tCall, 0.5, "outBack"); VK.set(call, { o: E.smooth((t - tCall) / 0.15), s: 0.8 + 0.2 * cu, y: (1 - cu) * 20 }); call.arrow.draw(VK.tw(t, tCall + 0.15, 0.4)); }
    });
  },
});
