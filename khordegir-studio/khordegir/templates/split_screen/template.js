/* split_screen — 2 to 4 photo panels side by side (viral-v2): "meanwhile…", before/after, three examples.
   Panels wipe in one by one in the reading order (each on its `at` word), each with its own Ken Burns in
   alternating directions; accent dividers draw between them; a label + sub sit on a gradient at the bottom of
   each panel; `focus` (1-based) brightens one panel and dims the rest.
   Fields: panels* [{image, label, sub, at}], title, focus. Pure function of t. */
Stage.template({
  name: "split_screen",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("split_screen needs stage/viral-kit.js");
    const E = VK.EASE;
    const P = VK.items(s.panels).slice(0, 4).map((p) => Object.assign({ label: p.label ?? p.text ?? "" }, p));
    const X = VK.ctx(s, A, { texts: [s.title, ...P.map((p) => p.label)], name: "split_screen" });
    const N = Math.max(1, P.length), G = 10, W = (1920 - G * (N - 1)) / N;
    X.root.style.background = "#000";
    const focus = Number(s.focus) || 0;
    const panels = P.map((p, i) => {
      const x = X.fa ? 1920 - (i + 1) * W - i * G : i * (W + G);
      const pn = VK.div(X.root, { position: "absolute", top: "0", bottom: "0", left: x + "px", width: W + "px", overflow: "hidden", background: "#0b1220" });
      const im = p.image ? VK.img(pn, X.res(p.image)) : null;
      VK.div(pn, { position: "absolute", left: "0", right: "0", bottom: "0", height: "52%", background: "linear-gradient(0deg, rgba(0,0,0,.85), transparent)" });
      const lb = VK.div(pn, { position: "absolute", left: "44px", right: "44px", bottom: "70px", textAlign: "start" });
      const num = VK.div(lb, { font: `900 40px/1 ${X.display}`, color: X.accent, marginBottom: "12px" }); num.textContent = VK.pad2(i + 1, X.dir);
      const l = VK.div(lb, { font: `900 ${N > 3 ? 52 : 64}px/1.15 ${X.display}`, color: "#fff" }, "t-h1"); VK.rich(l, p.label); VK.fit(l, { maxW: W - 88, maxH: 160, min: 34 });
      let sb = null;
      if (p.sub) { sb = VK.div(lb, { marginTop: "10px", font: `500 ${N > 3 ? 28 : 32}px/1.4 ${X.font}`, color: "rgba(248,250,252,.82)" }, "t-body"); VK.rich(sb, p.sub); }
      return { pn, im, lb, p, i };
    });
    const divs = P.slice(1).map((_, i) => VK.div(X.root, { position: "absolute", top: "0", bottom: "0", width: G + "px", left: (X.fa ? 1920 - (i + 1) * (W + G) : (i + 1) * W + i * G) + "px", background: X.accent, transformOrigin: "50% 0", transform: "scaleY(0)" }));
    let ttl = null;
    if (s.title) { ttl = VK.pill(X, X.root, s.title, { size: 34, bg: "rgba(8,10,16,.82)", color: "#fff", style: { position: "absolute", top: "60px", left: "50%", border: `2px solid ${X.accent}` } }); }
    const tP = panels.map((pn, i) => X.at(pn.p.at, null) ?? (0.2 + i * 0.45));
    for (let i = 1; i < N; i += 1) tP[i] = Math.max(tP[i], tP[i - 1] + 0.25);
    tP.forEach((t) => X.cue(t, "swoosh-reverse", "panel"));
    X.hold(Math.max(X.clock.end + 0.4, tP[N - 1] + 1.6));
    X.seek((t) => {
      panels.forEach((pn) => {
        const u = VK.tw(t, tP[pn.i], 0.7, "outExpo") * 100;
        pn.pn.style.clipPath = X.fa ? `inset(0 0 0 ${(100 - u).toFixed(2)}%)` : `inset(0 ${(100 - u).toFixed(2)}% 0 0)`;
        if (pn.im) { const k = E.inOutCubic((t - tP[pn.i]) / 9); const dir = pn.i % 2 ? 1 : -1; pn.im.style.transform = `translate3d(${(dir * 30 * k).toFixed(1)}px,0,0) scale(${(1.14 - 0.06 * k * (pn.i % 2 ? -1 : 1) - (pn.i % 2 ? 0.06 : 0)).toFixed(4)})`; }
        VK.rise(pn.lb, t, tP[pn.i] + 0.3, { dist: 30 });
        if (focus) { const f = E.smooth((t - tP[N - 1] - 0.4) / 0.5); pn.pn.style.filter = pn.i + 1 === focus ? "" : `brightness(${(1 - 0.6 * f).toFixed(2)}) grayscale(${(0.7 * f).toFixed(2)})`; }
      });
      divs.forEach((d, i) => { d.style.transform = `scaleY(${VK.tw(t, tP[i + 1] - 0.05, 0.5, "outQuint").toFixed(3)})`; });
      if (ttl) { VK.rise(ttl, t, 0.1, { dist: -20, blur: 0 }); ttl.style.translate = "-50% 0"; }
    });
  },
});
