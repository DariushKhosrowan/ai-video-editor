/* cause_chain — cause → effect chain lit by a travelling spark (viral-more). Nodes sit on a path in reading
   order (one row up to 4, a snake of two rows for 5–6); a glowing spark runs along the connector and ignites each
   node on the word that names it (pop + glow + its line of text rises). The last node can be the danger-coloured
   consequence. Fields: steps* [{text, icon (emoji/short), sub, at}], title, final (accent|danger). Pure function of t. */
Stage.template({
  name: "cause_chain",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("cause_chain needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const st = VK.items(s.steps).slice(0, 6);
    const X = VK.ctx(s, A, { texts: st.map((x) => x.text).concat([s.title]), name: "cause_chain" });
    const plate = VK.backdrop(X, null, { glow: true });
    const n = st.length;
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "54px", left: "0", right: "0", textAlign: "center", font: `900 ${X.fa ? 72 : 68}px/1.15 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxW: 1600, min: 44 }); }
    // node centres in reading order
    const pts = [];
    const ox = (x) => (X.fa ? 1920 - x : x);
    if (n <= 4) { const y = s.title ? 470 : 430; for (let i = 0; i < n; i += 1) pts.push([ox(260 + (n === 1 ? 700 : i * (1400 / (n - 1)))), y]); }
    else {
      const k = Math.ceil(n / 2), step = 1260 / (k - 1);
      for (let i = 0; i < n; i += 1) pts.push(i < k ? [ox(330 + i * step), 330] : [ox(1590 - (i - k) * step), 750]);
    }
    const svg = VK.svg(X.root);
    let d = `M ${pts[0][0]} ${pts[0][1]}`;
    const segs = [];
    for (let i = 1; i < n; i += 1) {
      const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
      const seg = y0 === y1 ? `C ${(x0 + x1) / 2} ${y0 - 70} ${(x0 + x1) / 2} ${y1 - 70} ${x1} ${y1}` : `C ${x0 + (X.fa ? -320 : 320)} ${y0} ${x1 + (X.fa ? -320 : 320)} ${y1} ${x1} ${y1}`;
      d += " " + seg; segs.push(seg);
    }
    VK.svgEl(svg, "path", { d, fill: "none", stroke: "rgba(255,255,255,.12)", "stroke-width": 8, "stroke-dasharray": "2 18", "stroke-linecap": "round" });
    const lit = VK.path(svg, d, { stroke: X.accent, "stroke-width": 8, filter: `drop-shadow(0 0 10px ${X.accent})` });
    // cumulative length at each node
    const probe = VK.svgEl(svg, "path", { d: `M ${pts[0][0]} ${pts[0][1]}`, fill: "none", stroke: "none" });
    const lens = [0];
    let acc = `M ${pts[0][0]} ${pts[0][1]}`;
    segs.forEach((sg) => { acc += " " + sg; probe.setAttribute("d", acc); lens.push(probe.getTotalLength()); });
    const total = lens[lens.length - 1] || 1;
    const spark = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: "34px", height: "34px", marginLeft: "-17px", marginTop: "-17px", borderRadius: "50%", background: "#fff", boxShadow: `0 0 20px 8px ${X.accent}, 0 0 60px 20px ${X.accent}88`, opacity: "0" });
    const finalCol = s.final === "accent" ? X.accent : X.danger;
    const nodes = st.map((it, i) => {
      const [x, y] = pts[i];
      const last = i === n - 1 && n > 1;
      const c = last ? finalCol : X.accent;
      const ring = VK.div(X.root, { position: "absolute", left: x - 80 + "px", top: y - 80 + "px", width: "160px", height: "160px", borderRadius: "50%", background: "#111827", border: "6px solid rgba(255,255,255,.18)",
        display: "flex", alignItems: "center", justifyContent: "center", font: `900 70px/1 ${X.display}`, color: "#fff" });
      ring.textContent = it.icon || VK.digits(String(i + 1), X.dir);
      const lab = VK.div(X.root, { position: "absolute", left: x - 210 + "px", top: y + 100 + "px", width: "420px", textAlign: "center", font: `800 ${X.fa ? 44 : 40}px/1.25 ${X.font}`, color: "#fff", opacity: "0" });
      VK.rich(lab, it.text || "");
      if (it.sub) { const sb = VK.div(lab, { marginTop: "6px", font: `500 ${X.fa ? 28 : 26}px/1.35 ${X.font}`, color: X.muted }); VK.rich(sb, it.sub); }
      VK.fit(lab, { maxH: n > 4 ? 150 : 230, min: 26 });
      return { ring, lab, c, x, y };
    });
    const times = [];
    let lastT = 0.5;
    st.forEach((it, i) => { const t = X.at(it.at, null); lastT = Math.max(t != null ? t : lastT + (i ? 1.0 : 0.1), lastT + (i ? 0.5 : 0)); times.push(lastT); X.cue(lastT, i === n - 1 && n > 1 ? "boom" : "pop", "node lights"); });
    for (let i = 1; i < n; i += 1) X.cue(times[i] - 0.45, "sweep", "spark travels");
    X.hold(Math.max(X.clock.end + 0.4, times[n - 1] + 2));
    X.seek((t) => {
      if (title) VK.rise(title, t, 0.05, { dist: 30 });
      // spark position: between node i-1 and i it travels during [times[i]-0.45, times[i]]
      let L = 0;
      for (let i = 1; i < n; i += 1) { const u = VK.tw(t, times[i] - 0.45, 0.45, "inOutCubic"); if (t >= times[i] - 0.45) L = VK.lerp(lens[i - 1], lens[i], u); }
      lit.draw(L / total);
      const moving = times.some((ti, i) => i > 0 && t >= ti - 0.45 && t < ti);
      if (moving) { const p = lit.getPointAtLength(L); spark.style.opacity = "1"; spark.style.transform = `translate3d(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px,0)`; } else spark.style.opacity = "0";
      nodes.forEach((k, i) => {
        const on = t >= times[i];
        const u = VK.tw(t, times[i], 0.5, "outBack");
        k.ring.style.opacity = E.smooth((t - 0.1 - i * 0.06) / 0.3).toFixed(3);
        k.ring.style.borderColor = on ? k.c : "rgba(255,255,255,.18)";
        k.ring.style.boxShadow = on ? `0 0 ${(50 * (0.6 + 0.4 * VK.pulse(t, times[i], 0.03, 0.6))).toFixed(0)}px ${k.c}` : "none";
        k.ring.style.background = on ? `radial-gradient(circle, ${k.c}55, #111827 70%)` : "#111827";
        k.ring.style.transform = `scale(${(on ? 0.85 + 0.15 * u : 0.85).toFixed(4)})`;
        VK.rise(k.lab, t, times[i] + 0.1, { dist: 22, dur: 0.5 });
      });
    });
  },
});
