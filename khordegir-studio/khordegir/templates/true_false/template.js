/* true_false — "true or false?" / myth vs fact reveal (viral-v2). The statement lands on a glass card, two
   answer buttons slide up, a countdown ring gives the viewer time to guess (an open loop), then the verdict
   slams: the right button fills, the stamp hits the card with a shake, the explanation settles underneath.
   Fields: statement*, verdict* (true|false), prompt, explanation, guess_seconds (0–5, default 3), verdict_at
   (word of say), true_label, false_label, image. Pure function of t. */
Stage.template({
  name: "true_false",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("true_false needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.statement, s.explanation], name: "true_false" });
    const isTrue = /^(true|yes|1|درست|صحیح|بله|fact|واقعیت)$/i.test(String(s.verdict ?? "").trim());
    const plate = VK.backdrop(X, s.image, { dim: 0.78, blur: 6, zoom: [1.05, 1.1], dur: 12 });
    const stage = VK.div(X.root, { position: "absolute", inset: "0" });

    const prompt = VK.pill(X, stage, s.prompt || X.label("TRUE OR FALSE?", "درست یا غلط؟"), { size: X.fa ? 34 : 30, style: { position: "absolute", top: "96px", left: "50%", translate: "-50% 0" } });

    const card = VK.div(stage, { position: "absolute", left: "250px", right: "250px", top: "215px", height: "380px", borderRadius: "36px", background: "linear-gradient(160deg, rgba(255,255,255,.10), rgba(255,255,255,.035))",
      border: "2px solid rgba(255,255,255,.14)", boxShadow: "0 50px 120px rgba(0,0,0,.5)", display: "flex", alignItems: "center", justifyContent: "center", padding: "40px 90px", backdropFilter: "blur(14px)" });
    VK.div(card, { position: "absolute", top: "0", [X.start]: "70px", width: "120px", height: "8px", borderRadius: "0 0 6px 6px", background: X.accent });
    const stmt = VK.div(card, { font: `800 ${X.fa ? 66 : 64}px/1.3 ${X.font}`, color: "#fff", textAlign: "center", maxWidth: "1280px" }, "t-hero");
    const words = VK.words(X, stmt, s.statement || "");
    VK.fit(stmt, { maxH: 300, min: 40 });

    // buttons
    const row = VK.div(stage, { position: "absolute", top: "650px", left: "0", right: "0", display: "flex", justifyContent: "center", gap: "260px" });
    const mkBtn = (label, col, glyph) => {
      const b = VK.div(row, { width: "440px", height: "128px", borderRadius: "30px", border: `5px solid ${col}`, color: col, display: "flex", alignItems: "center", justifyContent: "center", gap: "22px",
        font: `900 ${X.fa ? 58 : 52}px/1 ${X.display}`, background: "rgba(8,10,16,.45)", position: "relative", overflow: "hidden", textTransform: X.fa ? "none" : "uppercase" });
      const fill = VK.div(b, { position: "absolute", inset: "0", background: col, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
      const lab = VK.div(b, { position: "relative", display: "flex", gap: "18px", alignItems: "center" });
      VK.div(lab, { font: "900 54px/1 Inter, sans-serif" }).textContent = glyph;
      VK.rich(VK.div(lab, {}, "", "span"), label);
      b.fill = fill; b.lab = lab; b.col = col;
      return b;
    };
    const bT = mkBtn(s.true_label || X.label("TRUE", "درست"), X.good, "✓");
    const bF = mkBtn(s.false_label || X.label("FALSE", "غلط"), X.danger, "✗");
    const win = isTrue ? bT : bF, lose = isTrue ? bF : bT;
    const ring = VK.ring(X, stage, { size: 150, stroke: 12, color: X.accent });
    Object.assign(ring.style, { left: "885px", top: "639px" });

    const stamp = VK.stamp(X, card, isTrue ? X.label("✓ TRUE", "✓ درست") : X.label("✗ FALSE", "✗ غلط"), isTrue ? X.good : X.danger, { top: "-58px", [X.end]: "-40px" });

    let expl = null;
    if (s.explanation) {
      expl = VK.div(stage, { position: "absolute", left: "300px", right: "300px", top: "830px", textAlign: "center", font: `600 ${X.fa ? 40 : 38}px/1.5 ${X.font}`, color: "rgba(248,250,252,.92)" }, "t-body");
      VK.rich(expl, s.explanation); VK.fit(expl, { maxH: 130, min: 30 });
    }

    // timing
    const tw = VK.wordTimes(X, words, 0.45, 0.12);
    const tStmt = Math.min((tw[tw.length - 1] || 0.5) + 0.25, 3.2);
    const tBtn = tStmt + 0.1;
    const guess = VK.clamp(Number(s.guess_seconds ?? 3), 0, 5);
    const tV = Math.max(tBtn + 0.5 + guess, X.clock.t(s.verdict_at, 0, tBtn) || 0);
    const tG0 = tV - guess;
    for (let k = 0; k < Math.ceil(guess); k += 1) X.cue(tG0 + k, "countdown-beep", "guess " + (Math.ceil(guess) - k));
    X.cue(tV, "stamp-thud", "verdict"); X.cue(tV + 0.05, isTrue ? "success-chord" : "dun-dun-dun", "verdict sting");
    X.hold(Math.max(X.clock.end + 0.4, tV + 2.2));

    X.seek((t) => {
      plate.update(t);
      VK.rise(prompt, t, 0.05, { dist: -20, dur: 0.5, blur: 0 });
      prompt.style.translate = "-50% 0";
      const cu = VK.tw(t, 0.15, 0.7, "outQuint");
      VK.set(card, { o: E.smooth((t - 0.15) / 0.35), y: (1 - cu) * 50, s: 0.96 + 0.04 * cu });
      words.forEach((w, i) => VK.rise(w.el, t, Math.min(tw[i], tStmt - 0.1), { dist: 26, dur: 0.45, blur: 6 }));
      // buttons
      [bT, bF].forEach((b, i) => {
        const u = VK.tw(t, tBtn + i * 0.08, 0.6, "outBack");
        let o = E.smooth((t - tBtn - i * 0.08) / 0.3), sc = 0.9 + 0.1 * u;
        const v = VK.tw(t, tV, 0.35, "outExpo");
        if (b === lose) { o *= 1 - 0.65 * v; sc *= 1 - 0.06 * v; }
        if (b === win) { sc *= 1 + 0.08 * VK.pulse(t, tV + 0.05, 0.05, 0.6); }
        VK.set(b, { o, y: (1 - u) * 60, s: sc });
        b.fill.style.transform = `scaleX(${(b === win ? v : 0).toFixed(3)})`;
        b.lab.style.color = b === win && v > 0.5 ? "#0B0F17" : b.col;
      });
      // countdown
      const inG = guess > 0 && t >= tG0 - 0.2 && t < tV + 0.25;
      ring.style.opacity = (inG ? Math.min(E.smooth((t - tG0 + 0.2) / 0.2), 1 - E.smooth((t - tV) / 0.25)) : 0).toFixed(3);
      if (guess > 0) ring.set(1 - VK.clamp((t - tG0) / guess, 0, 1), VK.digits(String(Math.max(1, Math.ceil(tV - t))), X.dir));
      ring.style.transform = `scale(${(1 + 0.08 * VK.pulse(t, tG0 + Math.floor(Math.max(0, t - tG0)), 0.02, 0.3) * (inG ? 1 : 0)).toFixed(3)})`;
      // verdict
      stamp.update(t, tV);
      const sh = VK.shake(t, tV + 0.2, 0.4, 16, "tf");
      stage.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      if (expl) VK.rise(expl, t, tV + 0.55, { dist: 24, dur: 0.6 });
    });
  },
});
