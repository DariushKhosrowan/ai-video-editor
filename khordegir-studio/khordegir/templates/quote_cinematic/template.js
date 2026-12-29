/* quote_cinematic — a quote that is *performed* (viral-v2): giant quotation marks draw in, the quote's words
   rise in sync with the narration (starred words in the accent), the author's round portrait pops with a
   ring, the name + role settle under an accent rule. Blurred portrait as the backdrop.
   Fields: quote*, author*, role, image (portrait), year. Pure function of t. */
Stage.template({
  name: "quote_cinematic",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("quote_cinematic needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.quote, s.author], name: "quote_cinematic" });
    const plate = VK.backdrop(X, s.image, { dim: 0.86, blur: 22, zoom: [1.1, 1.18], dur: 12 });
    const hasP = Boolean(s.image);
    const col = VK.div(X.root, { position: "absolute", top: "0", bottom: "0", [X.start]: "170px", width: hasP ? "980px" : "1580px", display: "flex", flexDirection: "column", justifyContent: "center" });
    const qm = VK.div(col, { font: `900 260px/0.7 Georgia, "Times New Roman", serif`, color: X.accent, height: "130px", direction: "ltr", textAlign: X.fa ? "right" : "left" });
    qm.textContent = X.fa ? "«" : "“";
    const q = VK.div(col, { marginTop: "26px", font: `800 ${X.fa ? 70 : 66}px/1.42 ${X.font}`, color: "#fff" }, "t-quote");
    const words = VK.words(X, q, s.quote || "", { gap: "0.24em" });
    VK.fit(q, { maxH: 520, maxW: hasP ? 980 : 1580, min: 38 });
    const rule = VK.div(col, { marginTop: "40px", width: "120px", height: "6px", borderRadius: "3px", background: X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    const au = VK.div(col, { marginTop: "22px", font: `900 ${X.fa ? 48 : 44}px/1.2 ${X.display}`, color: "#fff" });
    VK.rich(au, s.author || "");
    let ro = null;
    if (s.role || s.year) { ro = VK.div(col, { marginTop: "6px", font: `500 ${X.fa ? 34 : 32}px/1.3 ${X.font}`, color: X.muted }); VK.rich(ro, [s.role, s.year ? VK.digits(String(s.year), X.dir) : ""].filter(Boolean).join(" · ")); }
    let por = null, ring = null;
    if (hasP) {
      por = VK.div(X.root, { position: "absolute", top: "290px", [X.end]: "160px", width: "500px", height: "500px", borderRadius: "50%", overflow: "hidden", boxShadow: "0 40px 100px rgba(0,0,0,.6)" });
      const pim = VK.img(por, X.res(s.image)); void pim;
      ring = VK.svg(X.root, 1920, 1080);
      const cx = X.fa ? 160 + 250 : 1920 - 160 - 250;
      ring.circ = VK.path(ring, `M ${cx} ${290 - 22} A 272 272 0 1 1 ${cx - 0.1} ${290 - 22}`, { stroke: X.accent, "stroke-width": 8 });
    }
    const tw = VK.wordTimes(X, words, 0.55, 0.14);
    const tQ = (tw[tw.length - 1] || 1) + 0.35;
    X.cue(0.2, "paper-slide", "quote");
    X.hold(Math.max(X.clock.end + 0.4, tQ + 1.6));
    X.seek((t) => {
      plate.update(t);
      const m = VK.tw(t, 0.15, 0.7, "outBack");
      VK.set(qm, { o: E.smooth((t - 0.15) / 0.2), s: 0.6 + 0.4 * m, y: (1 - m) * -30 });
      words.forEach((w, i) => VK.rise(w.el, t, tw[i], { dist: 22, dur: 0.45, blur: 6 }));
      rule.style.transform = `scaleX(${VK.tw(t, Math.min(tQ, 2.5), 0.6, "outQuint").toFixed(3)})`;
      VK.rise(au, t, Math.min(tQ, 2.5) + 0.15, { dist: 18 });
      if (ro) VK.rise(ro, t, Math.min(tQ, 2.5) + 0.3, { dist: 14 });
      if (por) { const pu = VK.tw(t, 0.35, 0.8, "outBack"); VK.set(por, { o: E.smooth((t - 0.35) / 0.3), s: 0.8 + 0.2 * pu }); por.firstChild.style.transform = `scale(${(1.06 + 0.05 * E.inOutCubic(t / 10)).toFixed(4)})`; ring.circ.draw(VK.tw(t, 0.6, 1.2, "inOutCubic")); }
    });
  },
});
