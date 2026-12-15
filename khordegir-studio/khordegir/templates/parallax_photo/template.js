/* parallax_photo — Ken Burns with 2.5D parallax (viral-v2). Three depth planes move at different speeds:
   the far plane (the photo, softly blurred and darkened), the subject plane (`fg_image`, a cut-out PNG, or —
   without one — a sharp feathered crop of the same photo around `focus`), and a near plane of drifting dust.
   The title sits between them, so the camera move reads as real depth (the "documentary photo" look).
   Fields: image*, fg_image, focus {x, y} (% of the photo), title, subtitle, eyebrow, move (push|pull|pan|rise),
   depth (0–1, default 0.6), text_position (lower|upper). Pure function of t. */
Stage.template({
  name: "parallax_photo",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("parallax_photo needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.title, s.subtitle], name: "parallax_photo" });
    const move = String(s.move || "push");
    const depth = VK.clamp(Number(s.depth ?? 0.6), 0, 1);
    const fx = VK.clamp(Number((s.focus && s.focus.x) ?? s.focus_x ?? 50), 5, 95), fy = VK.clamp(Number((s.focus && s.focus.y) ?? s.focus_y ?? 45), 5, 95);
    const far = VK.div(X.root, { position: "absolute", inset: "-60px", overflow: "hidden" });
    const farImg = VK.img(far, X.res(s.image), { filter: `blur(${(2 + 5 * depth).toFixed(1)}px) brightness(.62) saturate(1.1)` });
    let near = null;
    // subject plane: a real cut-out (fg_image) floats in front of the photo; without one, the SAME photo plane is
    // kept sharp around `focus` and an optical depth-of-field ring (backdrop blur, masked) sits in front — no
    // duplicated photo, so nothing ghosts while the planes travel at different speeds.
    let subj = null;
    if (s.fg_image) { subj = VK.div(X.root, { position: "absolute", inset: "-60px", overflow: "hidden" }); VK.img(subj, X.res(s.fg_image), { objectFit: "contain" }); }
    else {
      farImg.style.filter = "brightness(.78) saturate(1.08)";
      const dof = VK.div(X.root, { position: "absolute", inset: "0", backdropFilter: `blur(${(1.5 + 3 * depth).toFixed(1)}px)`, WebkitBackdropFilter: `blur(${(1.5 + 3 * depth).toFixed(1)}px)` });
      const mask = `radial-gradient(ellipse 46% 62% at ${fx}% ${fy}%, transparent 55%, #000 100%)`;
      dof.style.maskImage = mask; dof.style.WebkitMaskImage = mask;
    }
    VK.div(X.root, { position: "absolute", inset: "0", background: s.text_position === "upper" ? "linear-gradient(180deg, rgba(0,0,0,.7), transparent 55%)" : "linear-gradient(0deg, rgba(0,0,0,.75), transparent 55%)" });
    // title plane (between far and near)
    const tb = VK.div(X.root, { position: "absolute", [X.start]: "130px", width: "1250px", [s.text_position === "upper" ? "top" : "bottom"]: "130px" });
    let eb = null, ttl = null, sub = null;
    if (s.eyebrow) eb = VK.eyebrow(X, tb, s.eyebrow);
    if (s.title) { ttl = VK.div(tb, { marginTop: "14px", font: `900 ${X.fa ? 104 : 100}px/1.12 ${X.display}`, color: "#fff", textShadow: "0 12px 50px rgba(0,0,0,.6)" }, "t-hero"); VK.rich(ttl, s.title); VK.fit(ttl, { maxW: 1250, maxH: 250, min: 56 }); }
    if (s.subtitle) { sub = VK.div(tb, { marginTop: "16px", font: `500 ${X.fa ? 40 : 38}px/1.45 ${X.font}`, color: "rgba(248,250,252,.88)" }, "t-body"); VK.rich(sub, s.subtitle); }
    // near plane: dust motes
    near = VK.div(X.root, { position: "absolute", inset: "-80px", pointerEvents: "none" });
    const r = VK.rng(`${s._seed || s.image}:dust`);
    const motes = Array.from({ length: 26 }, () => { const sz = 3 + r() * 9; return { e: VK.div(near, { position: "absolute", left: r() * 2080 + "px", top: r() * 1240 + "px", width: sz + "px", height: sz + "px", borderRadius: "50%", background: "#fff", opacity: (0.08 + r() * 0.25).toFixed(2), filter: sz > 8 ? "blur(2px)" : "" }), ph: r() * 6.28, sp: 0.2 + r() * 0.5 }; });
    const D = Math.max(6, X.clock.end + 2);
    X.hold(Math.max(X.clock.end + 0.4, 3));
    X.seek((t) => {
      const u = E.inOutCubic(t / D);
      // camera path per move
      let z0 = 1.0, z1 = 1.1, px = 0, py = 0;
      if (move === "pull") { z0 = 1.12; z1 = 1.0; }
      if (move === "pan") { z0 = z1 = 1.08; px = 70 * X.sign; }
      if (move === "rise") { z0 = 1.04; z1 = 1.1; py = -50; }
      const z = VK.lerp(z0, z1, u);
      const plane = (k) => `translate3d(${(px * u * k).toFixed(2)}px,${(py * u * k).toFixed(2)}px,0) scale(${(1 + (z - 1) * k).toFixed(4)})`;
      far.style.transform = plane(subj ? 0.55 : 1);
      if (subj) subj.style.transform = plane(1 + depth * 0.9);
      near.style.transform = plane(1 + depth * 2.2);
      motes.forEach((m) => { m.e.style.translate = `${(Math.sin(t * m.sp + m.ph) * 18).toFixed(1)}px ${(-t * 14 * m.sp).toFixed(1)}px`; });
      tb.style.transform = `translate3d(${(px * u * 0.8).toFixed(2)}px,${(py * u * 0.8).toFixed(2)}px,0)`;
      if (eb) eb.update(t, 0.3);
      if (ttl) VK.rise(ttl, t, 0.45, { dist: 34, dur: 0.8, blur: 10 });
      if (sub) VK.rise(sub, t, 0.85, { dist: 20, dur: 0.7 });
      void farImg;
    });
  },
});
