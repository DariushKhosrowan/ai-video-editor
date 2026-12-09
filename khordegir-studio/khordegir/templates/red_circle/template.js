/* red_circle — the MrBeast / thumbnail callout on a photo (viral-more): on each callout's word the camera nudges
   toward it, a thick red hand-drawn circle draws around the spot, a fat red arrow slams in from the open side and a
   white outlined label (thumbnail type: black stroke) lands at the arrow's tail. Earlier callouts stay.
   Fields: image*, callouts* [{x, y, r (radius % of height), label, at, color}], title (top caption), zoom
   (camera push per callout, default 0.06). Coordinates are % of the frame. Pure function of t. */
Stage.template({
  name: "red_circle",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("red_circle needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const cs = VK.items(s.callouts).slice(0, 3);
    const X = VK.ctx(s, A, { texts: cs.map((c) => c.label).concat([s.title]), name: "red_circle" });
    const cam = VK.div(X.root, { position: "absolute", inset: "0", transformOrigin: "50% 50%" });
    const ph = VK.div(cam, { position: "absolute", inset: "0", overflow: "hidden" });
    if (s.image) VK.img(ph, X.res(s.image), { filter: "saturate(1.15) contrast(1.06)" });
    VK.div(cam, { position: "absolute", inset: "0", background: "radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,.45) 100%)" });
    const svg = VK.svg(cam);
    const lab = VK.div(cam, { position: "absolute", inset: "0" });
    const RED = "#FF1E1E";
    const times = [];
    let last = 0.35;
    cs.forEach((c, i) => { const t = X.at(c.at, null); last = Math.max(t != null ? t : last + (i ? 1.4 : 0.25), last + (i ? 0.6 : 0)); times.push(last); });
    const placed = [];
    const marks = cs.map((c, i) => {
      const cx = VK.toNum(c.x != null ? c.x : 50) / 100 * 1920, cy = VK.toNum(c.y != null ? c.y : 50) / 100 * 1080;
      const r = (VK.toNum(c.r || 12) / 100) * 1080;
      const col = c.color === "yellow" ? "#FFE600" : c.color === "green" ? "#22E36B" : RED;
      const circ = VK.path(svg, VK.handPath("circle", { x: cx - r, y: cy - r * 0.82, w: 2 * r - 68, h: 1.64 * r - 52 }, `rc${i}`), { stroke: col, "stroke-width": 15, filter: "drop-shadow(0 4px 8px rgba(0,0,0,.5))" });
      // arrow from the most open side: 8 candidate directions, scored by distance to the other callouts + frame
      const others = cs.map((o, j) => (j === i ? null : [VK.toNum(o.x != null ? o.x : 50) / 100 * 1920, VK.toNum(o.y != null ? o.y : 50) / 100 * 1080])).filter(Boolean).concat(placed);
      let best = -1e9, dx = 0, dy = -1;
      for (let k = 0; k < 8; k += 1) {
        const a = (k / 8) * Math.PI * 2 + Math.PI / 8, ux = Math.cos(a), uy = Math.sin(a);
        const tx = cx + ux * (r + 258), ty = cy + uy * (r * 0.82 + 258);
        let sc = Math.min(tx - 330, 1590 - tx, ty - 210, 870 - ty) * 3;
        const lx2 = cx + ux * (r + 450), ly2 = cy + uy * (r * 0.82 + 330);
        sc = Math.min(sc, 0) * 4 + Math.min(...others.map((o) => Math.min(Math.hypot(tx - o[0], ty - o[1]), Math.hypot(lx2 - o[0], ly2 - o[1]))), 900);
        sc -= Math.abs(uy) < 0.2 ? 0 : 20;
        if (s.title && ty < 250) sc -= 400;
        if (sc > best) { best = sc; dx = ux; dy = uy; }
      }
      const tipX = cx + dx * (r + 18), tipY = cy + dy * (r * 0.82 + 18);
      const len = 240;
      const tailX = VK.clamp(tipX + dx * len, 300, 1620), tailY = VK.clamp(tipY + dy * len, 220, 860);
      placed.push([tailX, tailY]);
      const ap = VK.arrowPath(tailX, tailY, tipX, tipY, `ra${i}`, 0.12, 54);
      const shaft = VK.path(svg, ap.shaft, { stroke: col, "stroke-width": 24, filter: "drop-shadow(0 4px 8px rgba(0,0,0,.5))" });
      const head = VK.path(svg, ap.head, { stroke: col, "stroke-width": 24 });
      let lb = null;
      if (c.label) {
        lb = VK.div(lab, { position: "absolute", left: tailX + "px", top: tailY + "px", font: `900 ${X.fa ? 76 : 74}px/1.1 ${X.display}`, color: "#fff", whiteSpace: "nowrap",
          WebkitTextStroke: "14px #000", paintOrder: "stroke fill", textShadow: "0 8px 24px rgba(0,0,0,.55)", opacity: "0", direction: X.dir, textTransform: X.fa ? "none" : "uppercase" });
        VK.rich(lb, c.label);
        // anchor the label beyond the tail, away from the circle
        const w = lb.offsetWidth, h = lb.offsetHeight;
        let lx = tailX - w / 2 + dx * (w / 2 + 20), ly = tailY - h / 2 + dy * (h / 2 + 20);
        lx = VK.clamp(lx, 230, 1690 - w); ly = VK.clamp(ly, 180, 900 - h);
        lb.style.left = lx + "px"; lb.style.top = ly + "px";
      }
      X.cue(times[i], "swish", "circle"); X.cue(times[i] + 0.35, "vine-boom", "arrow");
      return { cx, cy, circ, shaft, head, lb, t: times[i] };
    });
    let title = null;
    if (s.title) {
      title = VK.div(X.root, { position: "absolute", left: "0", right: "0", top: "60px", textAlign: "center", font: `900 ${X.fa ? 84 : 80}px/1.15 ${X.display}`, color: "#FFE600",
        WebkitTextStroke: "14px #000", paintOrder: "stroke fill", textShadow: "0 10px 30px rgba(0,0,0,.6)", textTransform: X.fa ? "none" : "uppercase", padding: "0 120px" });
      VK.rich(title, s.title); VK.fit(title, { maxH: 210, min: 48 });
    }
    const zk = s.zoom != null ? Number(s.zoom) : 0.06;
    X.hold(Math.max(X.clock.end + 0.4, (times[times.length - 1] || 0.5) + 2));
    X.seek((t) => {
      // camera: slow push + a nudge toward the newest callout
      let fx = 960, fy = 540, z = 1.02 + 0.03 * E.inOutCubic(t / 10);
      marks.forEach((m, i) => { const u = VK.tw(t, m.t, 0.7, "outCubic"); fx = VK.lerp(fx, m.cx, u * 0.5); fy = VK.lerp(fy, m.cy, u * 0.5); z += zk * u; });
      const sh = marks.reduce((a, m, i) => { const q = VK.shake(t, m.t + 0.35, 0.3, 12, `rcs${i}`); return { x: a.x + q.x, y: a.y + q.y }; }, { x: 0, y: 0 });
      cam.style.transformOrigin = `${fx.toFixed(1)}px ${fy.toFixed(1)}px`;
      cam.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0) scale(${z.toFixed(4)})`;
      const dr = (p, u) => { p.draw(u); p.style.opacity = u > 0.001 ? "1" : "0"; };
      marks.forEach((m) => {
        dr(m.circ, VK.tw(t, m.t, 0.45, "outCubic"));
        dr(m.shaft, VK.tw(t, m.t + 0.22, 0.14, "linear"));
        dr(m.head, VK.tw(t, m.t + 0.34, 0.08, "linear"));
        if (m.lb) { const u = E.outBack(VK.clamp((t - m.t - 0.38) / 0.35, 0, 1), 2.2); m.lb.style.opacity = t >= m.t + 0.38 ? "1" : "0"; m.lb.style.transform = `scale(${(0.4 + 0.6 * u).toFixed(3)}) rotate(${(-3 * (1 - u) - 2).toFixed(2)}deg)`; }
      });
      if (title) { const u = E.inExpo(VK.clamp((t - 0.1) / 0.22, 0, 1)); title.style.opacity = t >= 0.1 ? "1" : "0"; title.style.transform = `scale(${VK.lerp(1.6, 1, u).toFixed(3)})`; }
    });
  },
});
