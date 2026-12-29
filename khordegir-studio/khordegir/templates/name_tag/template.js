/* name_tag — broadcast lower third / name tag (viral-v2). Full-frame photo with a slow push; an accent bar
   wipes in at the lower start corner, the name plate slides out from under it (mask), the role plate follows,
   an optional badge chip pops above. Nothing sits in the centre of the frame (the face stays clear).
   Fields: name*, role, badge, image, side (start|end), at (word of say). Pure function of t. */
Stage.template({
  name: "name_tag",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("name_tag needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.name, s.role], name: "name_tag" });
    const plate = VK.backdrop(X, s.image, { dim: 0.12, zoom: [1.0, 1.08], pan: [-20, -6], dur: 12 });
    VK.div(X.root, { position: "absolute", left: "0", right: "0", bottom: "0", height: "460px", background: "linear-gradient(0deg, rgba(0,0,0,.72), transparent)" });
    const side = s.side === "end" ? X.end : X.start;
    const box = VK.div(X.root, { position: "absolute", bottom: "120px", [side]: "120px", display: "flex", alignItems: "stretch", gap: "0", flexDirection: "row" });
    const bar = VK.div(box, { width: "16px", background: X.accent, borderRadius: "4px", transformOrigin: "50% 100%" });
    const plates = VK.div(box, { overflow: "hidden", display: "flex", flexDirection: "column", alignItems: "flex-start" });
    const np = VK.div(plates, { background: "#F8FAFC", color: "#0B0F17", padding: "16px 36px 18px", font: `900 ${X.fa ? 66 : 62}px/1.15 ${X.display}`, whiteSpace: "nowrap" }, "t-h1");
    VK.rich(np, s.name || "");
    let rp = null;
    if (s.role) { rp = VK.div(plates, { background: "rgba(11,15,23,.9)", color: "#F8FAFC", padding: "12px 36px 14px", font: `600 ${X.fa ? 36 : 34}px/1.3 ${X.font}`, whiteSpace: "nowrap" }); VK.rich(rp, s.role); }
    let badge = null;
    if (s.badge) badge = VK.pill(X, X.root, s.badge, { size: 28, style: { position: "absolute", bottom: (rp ? 330 : 270) + "px", [side]: "136px" } });
    const t0 = X.at(s.at, 0.45);
    X.cue(t0, "swoosh-reverse", "lower third");
    X.hold(Math.max(X.clock.end + 0.4, t0 + 2.4));
    X.seek((t) => {
      plate.update(t);
      bar.style.transform = `scaleY(${VK.tw(t, t0, 0.35, "outExpo").toFixed(3)})`;
      const off = (el, t1) => { const u = VK.tw(t, t1, 0.6, "outExpo"); el.style.transform = `translate3d(${((1 - u) * -105 * (side === "right" ? -1 : 1)).toFixed(2)}%,0,0)`; };
      off(np, t0 + 0.18);
      if (rp) off(rp, t0 + 0.32);
      if (badge) { const u = VK.tw(t, t0 + 0.55, 0.45, "outBack"); VK.set(badge, { o: E.smooth((t - t0 - 0.55) / 0.15), y: (1 - u) * 20, s: 0.7 + 0.3 * u }); }
    });
  },
});
