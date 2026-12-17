/* map_dots — a world map whose places light up one by one on their spoken words (viral-v2): each dot drops in with a
   glow ring and a label chip (place + year), a counter in the corner counts the lit dots, the camera drifts slowly.
   Fields: dots* [{label, year, lat, lon, x, y, at}], title, eyebrow, caption, caption_at, map (default: the bundled
   dark world map, with the same lat/lon calibration as map_pin), color (accent|danger|good), counter_label, source.
   Pure function of t. */
Stage.template({
  name: "map_dots",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("map_dots needs stage/viral-kit.js");
    const E = VK.EASE;
    const dots = (Array.isArray(s.dots) ? s.dots : []).filter((d) => d && typeof d === "object").slice(0, 12);
    const X = VK.ctx(s, A, { texts: [s.title, s.caption, ...dots.map((d) => d.label)], name: "map_dots" });
    const col = s.color === "danger" ? X.danger : s.color === "good" ? X.good : X.accent;
    const cam = VK.div(X.root, { position: "absolute", inset: "0", transformOrigin: "50% 50%" });
    VK.img(cam, X.res(s.map || VK.asset("world-map-dark.jpg")), { filter: "saturate(.7) brightness(.85)" });
    VK.div(X.root, { position: "absolute", inset: "0", background: "radial-gradient(ellipse at 50% 50%, transparent 50%, rgba(0,0,0,.6) 100%)" });
    const layer = VK.div(cam, { position: "absolute", inset: "0" });
    let last = 0.4;
    const D = dots.map((d, i) => {
      const lat = d.lat != null ? VK.toNum(d.lat) : null, lon = d.lon != null ? VK.toNum(d.lon) : null;
      const px = d.x != null ? VK.toNum(d.x) : lon != null ? 48 + lon * 0.255 : 50;
      const py = d.y != null ? VK.toNum(d.y) : lat != null ? 59 - lat * 0.5 : 45;
      const g = VK.div(layer, { position: "absolute", left: px + "%", top: py + "%", width: "0", height: "0" });
      const ring = VK.div(g, { position: "absolute", width: "90px", height: "90px", left: "-45px", top: "-45px", borderRadius: "50%", border: `4px solid ${col}`, opacity: "0" });
      const dot = VK.div(g, { position: "absolute", width: "30px", height: "30px", left: "-15px", top: "-15px", borderRadius: "50%", background: col, boxShadow: `0 0 30px 10px ${col}88`, opacity: "0" });
      const side = String(d.side || (i % 2 ? "down" : "up"));
      const pos = side === "left" ? { right: "34px", top: "-30px" } : side === "right" ? { left: "34px", top: "-30px" } : side === "down" ? { left: "0", top: "30px" } : { left: "0", bottom: "30px" };
      const cx = side === "left" || side === "right" ? "" : "translateX(-50%) ";
      const chip = VK.div(g, Object.assign({ position: "absolute" }, pos, { padding: "10px 20px", borderRadius: "14px", background: "rgba(8,12,20,.85)", border: `2px solid ${col}`, whiteSpace: "nowrap", textAlign: "center", opacity: "0" }));
      chip._cx = cx;
      const l = VK.div(chip, { font: `800 30px/1.1 ${X.font}`, color: "#fff" }); VK.rich(l, d.label || "");
      if (d.year) { const y = VK.div(chip, { font: `700 24px/1.2 ${X.font}`, color: col, marginTop: "4px" }); y.textContent = VK.digits(String(d.year), X.dir); }
      const t = Math.max(last + 0.25, X.at(d.at, last + (i ? 0.7 : 0)) || last + (i ? 0.7 : 0));
      last = t;
      X.cue(t, "pop", d.label);
      return { ring, dot, chip, t };
    });
    const head = VK.div(X.root, { position: "absolute", top: "70px", [X.start]: "110px", maxWidth: "1100px" });
    let eb = null, title = null;
    if (s.eyebrow) eb = VK.eyebrow(X, head, s.eyebrow, { marginBottom: "12px" });
    if (s.title) { title = VK.div(head, { font: `900 ${X.fa ? 64 : 60}px/1.15 ${X.display}`, color: "#fff", textShadow: "0 6px 40px rgba(0,0,0,.8)" }, "t-h1"); VK.rich(title, s.title); VK.fit(title, { maxW: 1100, maxH: 160, min: 36 }); }
    const ctr = VK.div(X.root, { position: "absolute", top: "70px", [X.end]: "110px", textAlign: "center", padding: "16px 30px", borderRadius: "20px", background: "rgba(8,12,20,.78)", border: `3px solid ${col}` });
    const cn = VK.div(ctr, { font: `900 96px/1 ${X.display}`, color: col, fontVariantNumeric: "tabular-nums" });
    const cl = VK.div(ctr, { font: `700 24px/1.2 ${X.font}`, color: X.muted, marginTop: "6px", letterSpacing: X.fa ? "0" : ".12em", textTransform: X.fa ? "none" : "uppercase" });
    cl.textContent = s.counter_label || X.label("places", "مکان");
    let cap = null;
    const tCap = s.caption ? Math.max(last + 0.5, X.at(s.caption_at, last + 0.7) || last + 0.7) : last;
    if (s.caption) { cap = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", bottom: "70px", textAlign: "center", font: `800 ${X.fa ? 46 : 44}px/1.3 ${X.font}`, color: "#fff", textShadow: "0 4px 30px rgba(0,0,0,.9)" }, "t-h1"); VK.rich(cap, s.caption); VK.fit(cap, { maxW: 1500, maxH: 130, min: 30 }); }
    X.hold(Math.max(X.clock.end + 0.4, tCap + 1.5));
    X.seek((t) => {
      const u = E.inOutCubic(VK.clamp(t / 12, 0, 1));
      cam.style.transform = `scale(${(1.08 + 0.06 * u).toFixed(4)}) translate3d(${(-14 * u).toFixed(1)}px,${(-8 * u).toFixed(1)}px,0)`;
      if (eb) eb.update(t, 0.05);
      if (title) VK.rise(title, t, 0.12);
      let lit = 0;
      D.forEach((o) => {
        if (t >= o.t) lit += 1;
        const a = VK.tw(t, o.t, 0.45, "outBack");
        o.dot.style.opacity = t >= o.t ? "1" : "0";
        o.dot.style.transform = `scale(${(a * (1 + 0.08 * Math.sin((t - o.t) * 4))).toFixed(3)})`;
        const r = VK.clamp((t - o.t) / 1.1, 0, 1);
        o.ring.style.opacity = (t >= o.t ? 1 - r : 0).toFixed(3);
        o.ring.style.transform = `scale(${(0.3 + 1.4 * r).toFixed(3)})`;
        VK.set(o.chip, { o: E.smooth((t - o.t - 0.1) / 0.25), s: 0.8 + 0.2 * VK.tw(t, o.t + 0.1, 0.4, "outBack") });
        o.chip.style.transform = `${o.chip._cx}${o.chip.style.transform}`;
      });
      cn.textContent = VK.digits(String(lit), X.dir);
      ctr.style.opacity = E.smooth((t - 0.2) / 0.3).toFixed(3);
      if (cap) VK.rise(cap, t, tCap);
    });
  },
});
