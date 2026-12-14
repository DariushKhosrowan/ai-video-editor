/* but_wait — "but wait…" pattern interrupt / cliffhanger card (viral-v2). The picture freezes and loses its
   colour, an RGB-split glitch tears through it, the screen jolts, a huge "صبر کن…" / "BUT WAIT…" slams in with a
   record-scratch, then the twist question types in under it with a blinking caret — the open loop.
   Fields: sub* (the twist / question), text (default صبر کن… / BUT WAIT…), image (the frozen frame — reuse the
   previous beat's photo), at (word of say for the slam), style (glitch|scratch). Pure function of t. */
Stage.template({
  name: "but_wait",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("but_wait needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.sub, s.text], name: "but_wait" });
    const glitch = String(s.style || "glitch") !== "scratch";
    const frame = VK.div(X.root, { position: "absolute", inset: "0", overflow: "hidden" });
    const mk = (blend, tint) => { const w = VK.div(frame, { position: "absolute", inset: "0", mixBlendMode: blend || "normal" }); if (s.image) VK.img(w, X.res(s.image)); else w.style.background = "radial-gradient(ellipse at 50% 40%, #1f2a40, #05070c)"; if (tint) VK.div(w, { position: "absolute", inset: "0", background: tint, mixBlendMode: "multiply" }); return w; };
    const base = mk(null, null);
    const red = glitch ? mk("screen", "#ff0000") : null, cyan = glitch ? mk("screen", "#00ffff") : null;
    const slices = glitch ? Array.from({ length: 6 }, () => { const sl = mk(null, null); sl.style.opacity = "0"; return sl; }) : [];
    const scan = VK.div(X.root, { position: "absolute", inset: "0", backgroundImage: "repeating-linear-gradient(0deg, rgba(0,0,0,.25) 0 2px, transparent 2px 5px)", opacity: "0" });
    const dark = VK.div(X.root, { position: "absolute", inset: "0", background: "rgba(5,7,12,.55)", opacity: "0" });
    const pause = VK.div(X.root, { position: "absolute", top: "80px", [X.end]: "90px", display: "flex", gap: "14px", opacity: "0" });
    [0, 1].forEach(() => VK.div(pause, { width: "26px", height: "86px", borderRadius: "6px", background: X.danger }));
    const big = VK.div(X.root, { position: "absolute", left: "0", right: "0", top: "290px", textAlign: "center", font: `900 ${X.fa ? 210 : 190}px/1.05 ${X.display}`, color: "#fff", textShadow: `6px 0 0 ${X.danger}, -6px 0 0 #00E5FF, 0 20px 80px rgba(0,0,0,.7)`, opacity: "0" }, "t-hero");
    VK.rich(big, s.text || X.label("BUT WAIT…", "صبر کن…"));
    VK.fit(big, { maxW: 1760, min: 90 });
    const subBox = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", top: "640px", textAlign: "center" });
    const sub = VK.div(subBox, { display: "inline-block", padding: "22px 40px", borderRadius: "22px", background: "rgba(8,10,16,.82)", border: `3px solid ${X.accent}`, font: `800 ${X.fa ? 56 : 52}px/1.35 ${X.font}`, color: "#fff", textAlign: "center" }, "t-h1");
    VK.rich(sub, s.sub || "");
    VK.fit(sub, { maxW: 1500, maxH: 260, min: 34 });
    const tF = 0.12, tS = Math.max(0.3, X.clock.t(s.at, 0.3) || 0.3);
    const tSub = tS + 0.6;
    X.cue(tF, glitch ? "glitch-zap" : "vinyl-stop", "freeze"); X.cue(tS, "vine-boom", "but wait"); X.cue(tSub, "riser-cinematic", "twist");
    X.hold(Math.max(X.clock.end + 0.4, tSub + 2));
    X.seek((t) => {
      // freeze: colour drains, slow push stops dead
      const f = E.smooth((t - tF) / 0.25);
      base.style.filter = `grayscale(${f.toFixed(2)}) contrast(${(1 + 0.25 * f).toFixed(2)}) brightness(${(1 - 0.25 * f).toFixed(2)})`;
      base.style.transform = `scale(${(1.04 + 0.02 * Math.min(t, tF)).toFixed(4)})`;
      const gk = glitch ? Math.max(VK.pulse(t, tF + 0.05, 0.02, 0.35), VK.pulse(t, tS, 0.02, 0.3)) * (t > tF ? 1 : 0) : 0;
      if (red) { red.style.opacity = (0.45 * gk).toFixed(3); red.style.transform = `translate3d(${(gk * 22).toFixed(1)}px,0,0) scale(1.05)`; }
      if (cyan) { cyan.style.opacity = (0.45 * gk).toFixed(3); cyan.style.transform = `translate3d(${(-gk * 22).toFixed(1)}px,0,0) scale(1.05)`; }
      const fr = Math.floor(t * 30), rr = VK.rng(`bw:${fr}`);
      slices.forEach((sl) => {
        const on = gk > 0.15 && rr() < 0.7;
        const y0 = rr() * 95, h = 2 + rr() * 9;
        sl.style.opacity = on ? "1" : "0";
        sl.style.clipPath = `inset(${y0.toFixed(1)}% 0 ${(100 - y0 - h).toFixed(1)}% 0)`;
        sl.style.transform = `translate3d(${((rr() - 0.5) * 140 * gk).toFixed(1)}px,0,0) scale(1.05)`;
        sl.style.filter = "grayscale(1) contrast(1.3)";
      });
      scan.style.opacity = (0.5 * f).toFixed(3);
      dark.style.opacity = E.smooth((t - tS + 0.05) / 0.2).toFixed(3);
      pause.style.opacity = (f * (Math.floor(t * 2) % 2 ? 0.35 : 1)).toFixed(3);
      const v = VK.clamp((t - tS) / 0.2, 0, 1);
      big.style.opacity = t >= tS ? "1" : "0";
      const sh = VK.shake(t, tS + 0.18, 0.45, 22, "bw");
      big.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0) scale(${VK.lerp(2.2, 1, E.inExpo(v)).toFixed(3)}) rotate(${(sh.r * 2).toFixed(2)}deg)`;
      frame.style.transform = `translate3d(${(sh.x * 0.6).toFixed(1)}px,${(sh.y * 0.6).toFixed(1)}px,0)`;
      const su = VK.tw(t, tSub, 0.6, "outBack");
      VK.set(sub, { o: E.smooth((t - tSub) / 0.15), y: (1 - su) * 40, s: 0.85 + 0.15 * su });
    });
  },
});
