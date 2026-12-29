/* timeline_track — a camera that travels along a time track (viral-v2). Events pop on the line one by one
   (on their `at` word, else evenly over the narration); the accent line draws up to the newest event and the
   camera dollies so the newest one is always in frame. Time flows in the reading direction (right → left in
   Persian). Optional photo above each date; `current` gives one event the accent glow.
   Fields: events* [{date, title, text, image, at}], title, eyebrow, current (1-based), overview (true = pull back to
   the whole track at the end). Pure function of t. */
Stage.template({
  name: "timeline_track",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("timeline_track needs stage/viral-kit.js");
    const E = VK.EASE;
    const evs = VK.items(s.events).slice(0, 10).map((e) => Object.assign({ date: e.date ?? e.year ?? "", title: e.title ?? e.text ?? "", text: e.title ? (e.text || e.sub || "") : (e.sub || "") }, { image: e.image, at: e.at }));
    const X = VK.ctx(s, A, { texts: [s.title, ...evs.map((e) => e.title)], name: "timeline_track" });
    const N = Math.max(1, evs.length), M = 330, D = N > 1 ? Math.max(420, Math.min(560, (1920 - 2 * M) / (N - 1))) : 560;
    const CW = Math.min(460, D - 24);
    const hasImg = evs.some((e) => e.image);
    const plate = VK.backdrop(X, s.image || null, { dim: 0.55, blur: 2, zoom: [1.04, 1.1], dur: 14 });
    const head = VK.div(X.root, { position: "absolute", top: "104px", [X.start]: "120px", [X.end]: "120px", zIndex: "3" });
    let eb = null, ttl = null;
    if (s.eyebrow) eb = VK.eyebrow(X, head, s.eyebrow);
    if (s.title) { ttl = VK.div(head, { marginTop: "12px", font: `900 ${X.fa ? 64 : 60}px/1.2 ${X.display}` }, "t-hero"); VK.rich(ttl, s.title); VK.fit(ttl, { maxW: 1680, min: 44 }); }

    const worldW = M * 2 + (N - 1) * D;
    const world = VK.div(X.root, { position: "absolute", top: "0", height: "1080px", width: worldW + "px", [X.start]: "0" });
    const LY = hasImg ? 650 : 600;
    const base = VK.div(world, { position: "absolute", top: LY + "px", height: "6px", [X.start]: "0", width: worldW + "px", background: "rgba(255,255,255,.12)", borderRadius: "3px" });
    const prog = VK.div(world, { position: "absolute", top: LY + "px", height: "6px", [X.start]: "0", width: "0px", background: `linear-gradient(${X.fa ? 270 : 90}deg, ${X.accent}66, ${X.accent})`, borderRadius: "3px", boxShadow: `0 0 24px ${X.accent}88` });
    void base;
    const cur = Number(s.current) || 0;
    const nodes = evs.map((e, i) => {
      const x = M + i * D;
      const g = VK.div(world, { position: "absolute", [X.start]: x - CW / 2 + "px", width: CW + "px", top: "0", height: "1080px", textAlign: "center" });
      let img = null;
      if (e.image) img = VK.frame(X, g, e.image, { x: (CW - Math.min(420, CW - 20)) / 2, y: LY - 400, w: Math.min(420, CW - 20), h: 236, radius: 22 });
      const date = VK.div(g, { position: "absolute", left: "0", right: "0", top: (hasImg ? LY - 140 : LY - 190) + "px", font: `900 ${hasImg ? 78 : 120}px/1 ${X.display}`, color: i + 1 === cur ? X.accent : "#fff", direction: "ltr" });
      date.textContent = VK.digits(String(e.date), X.dir);
      const dot = VK.div(world, { position: "absolute", [X.start]: x - 20 + "px", top: LY - 17 + "px", width: "40px", height: "40px", borderRadius: "50%", background: X.bg, border: `8px solid ${X.accent}`, boxShadow: `0 0 0 10px ${X.accent}22` });
      const card = VK.div(g, { position: "absolute", left: "10px", right: "10px", top: LY + 62 + "px" });
      const tt = VK.div(card, { font: `800 ${X.fa ? 46 : 42}px/1.3 ${X.font}`, color: "#fff" }, "t-h1");
      VK.rich(tt, e.title); VK.fit(tt, { maxH: 112, min: 30 });
      let tx = null;
      if (e.text) { tx = VK.div(card, { marginTop: "10px", font: `500 ${X.fa ? 30 : 28}px/1.45 ${X.font}`, color: X.muted }, "t-body"); VK.rich(tx, e.text); VK.fit(tx, { maxH: 140, min: 24 }); }
      return { e, x, g, img, date, dot, card, i };
    });
    // timing: `at` words, else spread over the narration
    const span = Math.max(1.2, X.clock.end - 1.2);
    const tEv = nodes.map((n, i) => X.at(n.e.at, null) ?? (0.6 + (span * i) / Math.max(1, N)));
    for (let i = 1; i < N; i += 1) tEv[i] = Math.max(tEv[i], tEv[i - 1] + 0.45);
    tEv.forEach((t, i) => X.cue(t, i === 0 ? "pop" : "swish", "event " + (i + 1)));
    const tEnd = tEv[N - 1] + 1.0;
    const overview = s.overview === true || s.overview === "true";
    X.hold(Math.max(X.clock.end + 0.4, tEnd + (overview ? 1.8 : 0.8)));
    // camera offset (px along reading direction) that keeps event i in frame
    const shift = (i) => Math.max(0, M + i * D - (1920 - M));
    const fitK = Math.min(1, 1760 / worldW);

    X.seek((t) => {
      plate.update(t);
      if (eb) eb.update(t, 0.05);
      if (ttl) VK.rise(ttl, t, 0.15, { dist: 24 });
      let cam = 0;
      for (let i = 0; i < N; i += 1) cam = VK.lerp(cam, shift(i), VK.tw(t, tEv[i] - 0.35, 0.9, "inOutCubic"));
      const ov = overview ? VK.tw(t, tEnd, 1.3, "inOutCubic") : 0;
      const k = VK.lerp(1, fitK, ov);
      const ox = VK.lerp(-cam, (1920 - worldW * k) / 2, ov);
      world.style.transformOrigin = X.fa ? "100% 50%" : "0 50%";
      world.style.transform = `translate3d(${(X.sign * ox).toFixed(1)}px,${(ov * (540 - LY) * (1 - k)).toFixed(1)}px,0) scale(${k.toFixed(4)})`;
      // progress line up to the newest event
      let px = 0;
      for (let i = 0; i < N; i += 1) px = VK.lerp(px, M + i * D, VK.tw(t, tEv[i] - 0.3, 0.55, "outQuint"));
      prog.style.width = px.toFixed(1) + "px";
      nodes.forEach((n) => {
        const t0 = tEv[n.i];
        const u = VK.tw(t, t0, 0.5, "outBack");
        n.dot.style.transform = `scale(${u.toFixed(3)})`;
        n.dot.style.opacity = E.smooth((t - t0) / 0.15).toFixed(3);
        VK.rise(n.date, t, t0 + 0.05, { dist: 30, dur: 0.55 });
        VK.rise(n.card, t, t0 + 0.15, { dist: -24, dur: 0.6 });
        if (n.img) { n.img.update(t - t0); VK.rise(n.img, t, t0 - 0.05, { dist: 40, dur: 0.7, scale: 0.04 }); }
        if (n.i + 1 === cur) n.dot.style.boxShadow = `0 0 0 ${(10 + 8 * VK.pulse(t, t0 + 0.4, 0.1, 0.8)).toFixed(1)}px ${X.accent}33`;
      });
    });
  },
});
