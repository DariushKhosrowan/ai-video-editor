/* split_crack — two photos side by side with a crack tearing down the seam between them (viral-v2): the halves slide
   in, a jagged crack draws from top to bottom on `crack_at` with a hot glow, the halves jolt apart, then each side's
   label lands. For two powers / institutions / ideas in conflict (the Capitol vs the White House).
   Fields: a_image*, b_image*, a_label*, b_label*, a_sub, b_sub, title, crack_at, gap (px the halves move apart,
   default 26), color (accent|danger), source. Pure function of t. */
Stage.template({
  name: "split_crack",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("split_crack needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.a_label, s.b_label, s.title], name: "split_crack" });
    const col = s.color === "accent" ? X.accent : X.danger;
    X.root.style.background = "#05070c";
    const half = (src, side) => {
      const w = VK.div(X.root, { position: "absolute", top: "0", bottom: "0", width: "50%", [side]: "0", overflow: "hidden" });
      const im = src ? VK.img(w, X.res(src), { transformOrigin: "50% 50%" }) : null;
      VK.div(w, { position: "absolute", inset: "0", background: "linear-gradient(180deg, rgba(5,8,14,.15) 40%, rgba(5,8,14,.85) 100%)" });
      return { w, im };
    };
    // a = reading-start side
    const L = half(s.a_image, X.start), R = half(s.b_image, X.end);
    const rng = VK.rng("crack:" + (s.a_label || "") + (s.b_label || ""));
    const pts = [];
    for (let k = 0; k <= 14; k += 1) pts.push([960 + (k === 0 || k === 14 ? 0 : (rng() - 0.5) * 70), (1080 / 14) * k]);
    const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
    const svg = VK.svg(X.root, 1920, 1080, { position: "absolute", inset: "0", pointerEvents: "none" });
    const glow = VK.svgEl(svg, "path", { d, fill: "none", stroke: col, "stroke-width": "26", "stroke-linejoin": "bevel", opacity: "0.55", filter: "blur(10px)" });
    const core = VK.svgEl(svg, "path", { d, fill: "none", stroke: "#fff", "stroke-width": "7", "stroke-linejoin": "bevel" });
    const len = 1400;
    [glow, core].forEach((p) => { p.setAttribute("stroke-dasharray", `${len} ${len}`); p.setAttribute("stroke-dashoffset", String(len)); });
    const lab = (txt, sub, side) => {
      const b = VK.div(X.root, { position: "absolute", bottom: "90px", [side]: "90px", width: "760px", textAlign: side === "left" ? "left" : "right" });
      const t1 = VK.div(b, { font: `900 ${X.fa ? 80 : 76}px/1.05 ${X.display}`, color: "#fff", textShadow: "0 6px 40px rgba(0,0,0,.9)" }, "t-hero"); VK.rich(t1, txt || "");
      VK.fit(t1, { maxW: 760, maxH: 170, min: 40 });
      if (sub) { const t2 = VK.div(b, { marginTop: "10px", font: `700 ${X.fa ? 38 : 36}px/1.3 ${X.font}`, color: X.accent }); VK.rich(t2, sub); VK.fit(t2, { maxW: 760, maxH: 100, min: 26 }); }
      return b;
    };
    const la = lab(s.a_label, s.a_sub, X.start), lb = lab(s.b_label, s.b_sub, X.end);
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "70px", left: "50%", transform: "translateX(-50%)", padding: "16px 36px", borderRadius: "16px", background: "rgba(8,10,16,.82)", border: `3px solid ${col}`, font: `900 ${X.fa ? 54 : 50}px/1.1 ${X.display}`, color: "#fff", whiteSpace: "nowrap" }, "t-h1"); VK.rich(title, s.title); VK.fit(title, { maxW: 1300, min: 30 }); }
    const tC = Math.max(0.5, X.at(s.crack_at, 0.8) || 0.8), gap = s.gap != null ? VK.toNum(s.gap) : 26;
    X.cue(0.05, "whoosh", "halves"); X.cue(tC, "boom", "crack"); X.cue(tC + 0.6, "swish", "labels");
    X.hold(Math.max(X.clock.end + 0.4, tC + 2.2));
    X.seek((t) => {
      const inU = VK.tw(t, 0, 0.6, "outQuint");
      const sep = gap * E.outBack(VK.clamp((t - tC - 0.15) / 0.45, 0, 1));
      const sh = VK.shake(t, tC + 0.1, 0.45, 18, "sc");
      const sgn = X.fa ? -1 : 1;
      L.w.style.transform = `translate3d(${((1 - inU) * -300 * sgn - sep * sgn + sh.x).toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      R.w.style.transform = `translate3d(${((1 - inU) * 300 * sgn + sep * sgn + sh.x).toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      const kb = E.inOutCubic(VK.clamp(t / 10, 0, 1));
      if (L.im) L.im.style.transform = `scale(${(1.04 + 0.06 * kb).toFixed(4)})`;
      if (R.im) R.im.style.transform = `scale(${(1.04 + 0.06 * kb).toFixed(4)})`;
      const cu = E.outExpo(VK.clamp((t - tC) / 0.35, 0, 1));
      const off = (len * (1 - cu)).toFixed(1);
      core.setAttribute("stroke-dashoffset", off); glow.setAttribute("stroke-dashoffset", off);
      glow.setAttribute("opacity", (t >= tC ? 0.45 + 0.35 * VK.pulse(t, tC + 0.3, 0.1, 0.8) : 0).toFixed(3));
      VK.rise(la, t, tC + 0.6); VK.rise(lb, t, tC + 0.75);
      if (title) { title.style.opacity = E.smooth((t - 0.2) / 0.3).toFixed(3); }
    });
  },
});
