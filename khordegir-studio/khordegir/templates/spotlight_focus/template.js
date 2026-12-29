/* spotlight_focus — "look here": the photo dims and blurs except a soft-edged spotlight that glides from spot to
   spot on the narration words (viral-more). A thin ring traces each spot, its label chip lands beside it and the
   camera leans in a little. Before the first spot the whole photo is clear, so the cut never starts dark.
   Fields: image*, spots* [{x, y, r (% of height), label, at}], dim (0–1, default .72), title. Pure function of t. */
Stage.template({
  name: "spotlight_focus",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("spotlight_focus needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const spots = VK.items(s.spots).slice(0, 4);
    const X = VK.ctx(s, A, { texts: spots.map((p) => p.label).concat([s.title]), name: "spotlight_focus" });
    const cam = VK.div(X.root, { position: "absolute", inset: "0" });
    const base = VK.div(cam, { position: "absolute", inset: "-20px" });
    const dim = VK.clamp(s.dim != null ? Number(s.dim) : 0.72, 0, 0.95);
    const bimg = s.image ? VK.img(base, X.res(s.image)) : null;
    const sharp = VK.div(cam, { position: "absolute", inset: "-20px" });
    if (s.image) VK.img(sharp, X.res(s.image), { filter: "saturate(1.12) contrast(1.05)" });
    const ring = VK.div(cam, { position: "absolute", left: "0", top: "0", borderRadius: "50%", border: `5px solid ${X.accent}`, boxShadow: `0 0 30px ${X.accent}88`, opacity: "0" });
    const labs = spots.map((p) => { const l = VK.div(cam, { position: "absolute", left: "0", top: "0", padding: "14px 28px", borderRadius: "16px", background: X.accent, color: "#0B0F17", font: `900 ${X.fa ? 44 : 40}px/1.15 ${X.font}`, whiteSpace: "nowrap", opacity: "0", boxShadow: "0 16px 40px rgba(0,0,0,.6)" }); VK.rich(l, p.label || ""); return l; });
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "50px", [X.start]: "100px", font: `900 ${X.fa ? 66 : 62}px/1.15 ${X.display}`, color: "#fff", textShadow: "0 6px 30px rgba(0,0,0,.85)" }, "t-hero"); VK.rich(title, s.title); }
    const P = spots.map((p) => ({ x: VK.toNum(p.x != null ? p.x : 50) / 100 * 1920, y: VK.toNum(p.y != null ? p.y : 50) / 100 * 1080, r: VK.toNum(p.r || 16) / 100 * 1080 }));
    const times = [];
    let last = 0.6;
    spots.forEach((p, i) => { const t = X.at(p.at, null); last = Math.max(t != null ? t : last + (i ? 1.6 : 0.3), last + (i ? 0.6 : 0)); times.push(last); X.cue(last, i ? "swish" : "whoosh-silk", "spotlight"); });
    X.hold(Math.max(X.clock.end + 0.4, (times[times.length - 1] || 0.6) + 2));
    X.seek((t) => {
      // current spotlight = blend of previous → current spot
      let cur = P[0], prev = P[0], u = 1, idx = -1;
      for (let i = 0; i < P.length; i += 1) if (t >= times[i] - 0.35) idx = i;
      if (idx >= 0) { cur = P[idx]; prev = P[Math.max(0, idx - 1)]; u = idx === 0 ? 1 : VK.tw(t, times[idx] - 0.35, 0.7, "inOutCubic"); }
      const x = VK.lerp(prev.x, cur.x, u), y = VK.lerp(prev.y, cur.y, u), r = VK.lerp(prev.r, cur.r, u);
      const on = idx >= 0 ? E.smooth((t - (times[0] - 0.35)) / 0.6) : 0;
      // base: dim + blur grows with `on`
      if (bimg) bimg.style.filter = `blur(${(10 * on).toFixed(1)}px) brightness(${(1 - dim * on).toFixed(3)}) saturate(${(1 - 0.5 * on).toFixed(3)})`;
      const R = VK.lerp(1600, r, on);
      sharp.style.clipPath = `circle(${R.toFixed(1)}px at ${(x + 20).toFixed(1)}px ${(y + 20).toFixed(1)}px)`;
      sharp.style.webkitMaskImage = "";
      ring.style.width = ring.style.height = (2 * r).toFixed(1) + "px";
      ring.style.transform = `translate3d(${(x - r).toFixed(1)}px,${(y - r).toFixed(1)}px,0)`;
      ring.style.opacity = (on * (idx >= 0 ? 1 : 0)).toFixed(3);
      // camera lean
      const z = 1 + 0.06 * on;
      cam.style.transformOrigin = `${x.toFixed(1)}px ${y.toFixed(1)}px`;
      cam.style.transform = `scale(${z.toFixed(4)})`;
      labs.forEach((l, i) => {
        const p = P[i];
        const show = idx === i ? E.smooth((t - times[i]) / 0.25) : 0;
        l.style.opacity = show.toFixed(3);
        const w = l.offsetWidth, h = l.offsetHeight;
        let lx = p.x + (p.x > 960 ? -p.r - 40 - w : p.r + 40), ly = p.y - h / 2;
        lx = VK.clamp(lx, 60, 1860 - w); ly = VK.clamp(ly, 60, 1020 - h);
        l.style.transform = `translate3d(${(lx + (1 - show) * 30 * (p.x > 960 ? 1 : -1)).toFixed(1)}px,${ly.toFixed(1)}px,0)`;
      });
      if (title) VK.rise(title, t, 0.1, { dist: 24 });
    });
  },
});
