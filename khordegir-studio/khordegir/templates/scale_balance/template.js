/* scale_balance — weigh two things (viral-more). A balance scale builds; the items of each side drop into their pan
   on their words (each one a chip that lands with a bounce and nudges the beam); on `tip_at` the beam tips toward
   the heavier side with an under-damped spring, that side glows, and the verdict line lands.
   Side a = the start side (right in a Persian deck). Fields: a_label*, b_label*, a_items, b_items (lists, "text | at"
   or {text, at}), a_weight, b_weight (numbers; default = item counts), verdict, tip_at, title. Pure function of t. */
Stage.template({
  name: "scale_balance",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("scale_balance needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const ai = VK.items(s.a_items).slice(0, 4), bi = VK.items(s.b_items).slice(0, 4);
    const X = VK.ctx(s, A, { texts: [s.a_label, s.b_label, s.verdict, s.title], name: "scale_balance" });
    const plate = VK.backdrop(X, null, { glow: true });
    const PX = 960, PY = s.title ? 400 : 360, HALF = 560;
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "50px", left: "0", right: "0", textAlign: "center", font: `900 ${X.fa ? 72 : 68}px/1.15 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxW: 1600, min: 44 }); }
    const svg = VK.svg(X.root);
    const metal = "#CBD5E1";
    // stand
    VK.svgEl(svg, "path", { d: `M ${PX} ${PY} L ${PX - 26} 960 L ${PX + 26} 960 Z`, fill: "#64748B" });
    VK.svgEl(svg, "rect", { x: PX - 190, y: 950, width: 380, height: 34, rx: 17, fill: "#475569" });
    const beamG = VK.svgEl(svg, "g", {});
    VK.svgEl(beamG, "rect", { x: PX - HALF - 20, y: PY - 11, width: 2 * HALF + 40, height: 22, rx: 11, fill: metal });
    VK.svgEl(svg, "circle", { cx: PX, cy: PY, r: 26, fill: X.accent, stroke: "#0B0F17", "stroke-width": 6 });
    const aW = s.a_weight != null && s.a_weight !== "" ? VK.toNum(s.a_weight) : ai.length;
    const bW = s.b_weight != null && s.b_weight !== "" ? VK.toNum(s.b_weight) : bi.length;
    const aSide = X.fa ? 1 : -1; // +1 = right end
    const mkPan = (label, items, side, key) => {
      const g = VK.svgEl(svg, "g", {});
      const strings = [VK.svgEl(g, "line", { stroke: "rgba(203,213,225,.7)", "stroke-width": 4 }), VK.svgEl(g, "line", { stroke: "rgba(203,213,225,.7)", "stroke-width": 4 })];
      const pan = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: "520px", height: "280px", marginLeft: "-260px" });
      const dish = VK.div(pan, { position: "absolute", left: "0", right: "0", bottom: "0", height: "54px", borderRadius: "0 0 260px 260px / 0 0 54px 54px", background: `linear-gradient(${metal}, #94A3B8)`, boxShadow: "0 20px 40px rgba(0,0,0,.45)" });
      const stack = VK.div(pan, { position: "absolute", left: "30px", right: "30px", bottom: "56px", display: "flex", flexDirection: "column-reverse", alignItems: "center", gap: "8px" });
      const chips = items.map((it) => {
        const c = VK.div(stack, { padding: "12px 26px", borderRadius: "16px", background: "rgba(248,250,252,.95)", color: "#0B0F17", font: `800 ${X.fa ? 36 : 34}px/1.2 ${X.font}`, boxShadow: "0 10px 24px rgba(0,0,0,.35)", whiteSpace: "nowrap", maxWidth: "460px", overflow: "hidden", textOverflow: "ellipsis", opacity: "0" });
        VK.rich(c, it.text); return { c, it };
      });
      const lab = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: "560px", marginLeft: "-280px", textAlign: "center", font: `900 ${X.fa ? 52 : 48}px/1.2 ${X.display}`, color: "#fff" });
      VK.rich(lab, label || "");
      VK.fit(lab, { maxW: 540, min: 30 });
      return { g, strings, pan, dish, chips, lab, side, key };
    };
    const pa = mkPan(s.a_label, ai, aSide, "a"), pb = mkPan(s.b_label, bi, -aSide, "b");
    let verdict = null;
    if (s.verdict) { verdict = VK.div(X.root, { position: "absolute", left: "0", right: "0", bottom: "40px", textAlign: "center", font: `800 ${X.fa ? 50 : 46}px/1.3 ${X.font}`, color: "#fff", padding: "0 200px", opacity: "0" }); VK.rich(verdict, s.verdict); VK.fit(verdict, { maxH: 140, min: 30 }); }
    // timing
    const drops = [];
    let last = 0.5;
    const all = [];
    ai.forEach((it, i) => all.push({ p: pa, i, at: it.at }));
    bi.forEach((it, i) => all.push({ p: pb, i, at: it.at }));
    all.forEach((d) => { d.t0 = X.at(d.at, null); });
    all.sort((x, y) => (x.t0 == null ? 1e9 : x.t0) - (y.t0 == null ? 1e9 : y.t0));
    all.forEach((d, k) => { last = Math.max(d.t0 != null ? d.t0 : last + (k ? 0.6 : 0.1), last + (k ? 0.25 : 0)); d.t = last; drops.push(d); X.cue(d.t + 0.3, "card", "item drops"); });
    const tLastDrop = drops.length ? drops[drops.length - 1].t : 0.6;
    const tTip = Math.max(tLastDrop + 0.5, X.at(s.tip_at, tLastDrop + 0.8));
    const tilt = (aW === bW ? 0 : (aW > bW ? 1 : -1) * aSide) * Math.min(12, 4 + 10 * Math.abs(aW - bW) / Math.max(1, aW + bW));
    X.cue(tTip, "dun-dun-dun", "scale tips");
    X.hold(Math.max(X.clock.end + 0.4, tTip + 2));
    const heavier = aW === bW ? null : aW > bW ? pa : pb;
    X.seek((t) => {
      if (title) VK.rise(title, t, 0.05, { dist: 30 });
      svg.style.opacity = E.smooth(t / 0.3).toFixed(3);
      // nudge per landed item (the pan it fell in dips a little), then the real tip
      let ang = 0;
      drops.forEach((d) => { const k = VK.pulse(t, d.t + 0.3, 0.03, 0.6); ang += k * 2.2 * d.p.side; });
      ang += tilt * VK.tw(t, tTip, 1.1, "spring");
      beamG.setAttribute("transform", `rotate(${ang.toFixed(3)} ${PX} ${PY})`);
      const ra = ang * Math.PI / 180;
      [pa, pb].forEach((p) => {
        const ex = PX + p.side * HALF * Math.cos(ra), ey = PY + p.side * HALF * Math.sin(ra);
        const panTop = ey + 90, dishY = panTop + 280 - 54;
        p.strings[0].setAttribute("x1", ex); p.strings[0].setAttribute("y1", ey); p.strings[0].setAttribute("x2", ex - 240); p.strings[0].setAttribute("y2", dishY + 4);
        p.strings[1].setAttribute("x1", ex); p.strings[1].setAttribute("y1", ey); p.strings[1].setAttribute("x2", ex + 240); p.strings[1].setAttribute("y2", dishY + 4);
        p.pan.style.transform = `translate3d(${ex.toFixed(1)}px,${panTop.toFixed(1)}px,0)`;
        p.lab.style.transform = `translate3d(${ex.toFixed(1)}px,${(ey - 120).toFixed(1)}px,0)`;
        p.lab.style.opacity = E.smooth((t - 0.2) / 0.3).toFixed(3);
        const glow = p === heavier ? E.smooth((t - tTip - 0.3) / 0.4) : 0;
        p.dish.style.boxShadow = `0 20px 40px rgba(0,0,0,.45), 0 0 ${(70 * glow).toFixed(0)}px ${X.accent}`;
        p.lab.style.color = glow > 0.5 ? X.accent : "#fff";
      });
      drops.forEach((d) => {
        const c = d.p.chips[d.i].c;
        const u = VK.tw(t, d.t, 0.45, "outBack");
        c.style.opacity = t >= d.t ? "1" : "0";
        c.style.transform = `translate3d(0,${((1 - Math.min(1, u)) * -260).toFixed(1)}px,0) scale(${(0.9 + 0.1 * Math.min(1, u)).toFixed(3)})`;
      });
      if (verdict) VK.rise(verdict, t, tTip + 0.6, { dist: 24 });
    });
  },
});
