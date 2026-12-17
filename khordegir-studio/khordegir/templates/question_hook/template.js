/* question_hook — question / poll hook (viral-v2). The question builds word by word on the narration, answer
   options pop in as cards (الف ب ج د / A B C D), a timer bar drains while the viewer thinks (pause-and-guess),
   then either the right answer fills green with a ✓ and the others dim (answer set), poll results fill as bars
   (results set), or a "comment your answer" chip pulses (open loop).
   Fields: question*, options (≤4), answer (1-based), results (percentages), eyebrow, guess_seconds, reveal_at,
   cta, image. Pure function of t. */
Stage.template({
  name: "question_hook",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("question_hook needs stage/viral-kit.js");
    const E = VK.EASE;
    const opts = VK.items(s.options).slice(0, 4);
    const X = VK.ctx(s, A, { texts: [s.question, ...opts.map((o) => o.text)], name: "question_hook" });
    const ans = Number(s.answer) || 0;
    const res = Array.isArray(s.results) ? s.results.map(VK.toNum) : [];
    const plate = VK.backdrop(X, s.image, { dim: 0.82, blur: 10, zoom: [1.05, 1.12], dur: 12 });
    const eb = VK.pill(X, X.root, s.eyebrow || X.label("QUICK QUESTION", "یک سؤال"), { size: 30, style: { position: "absolute", top: "90px", left: "50%" } });
    const qMark = VK.div(X.root, { position: "absolute", top: "120px", [X.end]: "90px", font: `900 520px/1 ${X.display}`, color: X.accent, opacity: "0", transform: "rotate(10deg)" });
    qMark.textContent = X.fa ? "؟" : "?";
    qMark.setAttribute("data-decorative", "1"); // a giant decorative glyph, not text: keep the safe-area auto-fit off it
    const q = VK.div(X.root, { position: "absolute", left: "180px", right: "180px", top: opts.length ? "190px" : "300px", textAlign: "center", font: `900 ${X.fa ? 84 : 80}px/1.25 ${X.display}`, color: "#fff" }, "t-hero");
    const words = VK.words(X, q, s.question || "");
    VK.fit(q, { maxH: opts.length ? 260 : 420, min: 48 });

    const letters = X.fa ? ["الف", "ب", "ج", "د"] : ["A", "B", "C", "D"];
    const grid = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", top: "520px", display: "grid", gridTemplateColumns: opts.length > 2 ? "1fr 1fr" : `repeat(${Math.max(1, opts.length)}, 1fr)`, gap: "26px" });
    const cards = opts.map((o, i) => {
      const c = VK.div(grid, { position: "relative", height: "130px", borderRadius: "26px", background: "rgba(255,255,255,.07)", border: "3px solid rgba(255,255,255,.14)", display: "flex", alignItems: "center", gap: "26px", padding: "0 34px", overflow: "hidden" });
      const fill = VK.div(c, { position: "absolute", top: "0", bottom: "0", [X.start]: "0", width: "0%", background: X.good, opacity: ".9" });
      const L = VK.div(c, { position: "relative", minWidth: "74px", height: "74px", padding: "0 14px", borderRadius: "18px", background: X.accent, color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 ${X.fa ? 32 : 40}px/1 ${X.display}` });
      L.textContent = letters[i];
      const tx = VK.div(c, { position: "relative", flex: "1", font: `800 ${X.fa ? 44 : 42}px/1.2 ${X.font}`, color: "#fff", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" });
      VK.rich(tx, o.text);
      const pc = VK.div(c, { position: "relative", font: `900 44px/1 ${X.display}`, color: "#fff", opacity: "0", direction: "ltr" });
      return { c, fill, L, tx, pc, i };
    });
    const timer = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", top: opts.length > 2 ? "860px" : "700px", height: "14px", borderRadius: "7px", background: "rgba(255,255,255,.1)", overflow: "hidden", opacity: "0" });
    const tfill = VK.div(timer, { height: "100%", width: "100%", background: X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    const cta = VK.pill(X, X.root, s.cta || X.label("Comment your answer ↓", "جوابت را کامنت کن ↓"), { size: 36, bg: "#fff", style: { position: "absolute", bottom: "70px", left: "50%", opacity: "0" } });

    const tw = VK.wordTimes(X, words, 0.4, 0.12);
    const tQ = Math.min((tw[tw.length - 1] || 0.5) + 0.2, 3.5);
    const tO = cards.map((c, i) => tQ + 0.1 + i * 0.16);
    const guess = VK.clamp(Number(s.guess_seconds ?? (opts.length ? 3 : 0)), 0, 6);
    const tG = (tO[tO.length - 1] || tQ) + 0.45;
    const tRev = Math.max(tG + guess, X.clock.t(s.reveal_at, 0, tG) || 0);
    const hasReveal = ans > 0 || res.length > 0;
    tO.forEach((t) => X.cue(t, "pop", "option"));
    if (guess) X.cue(tG, "countdown-beep", "think");
    if (hasReveal) X.cue(tRev, ans ? "success-chord" : "ding", "reveal"); else X.cue(tRev, "bubble", "cta");
    X.hold(Math.max(X.clock.end + 0.4, tRev + 1.8));

    X.seek((t) => {
      plate.update(t);
      VK.rise(eb, t, 0.05, { dist: -20, dur: 0.45, blur: 0 }); eb.style.translate = "-50% 0";
      qMark.style.opacity = (0.12 * E.smooth((t - 0.2) / 0.6)).toFixed(3);
      qMark.style.transform = `rotate(${(10 - 4 * E.inOutCubic(t / 8)).toFixed(2)}deg) scale(${(1 + 0.04 * E.inOutCubic(t / 8)).toFixed(4)})`;
      words.forEach((w, i) => VK.rise(w.el, t, Math.min(tw[i], tQ - 0.1), { dist: 34, dur: 0.45, blur: 8, ease: "outBack" }));
      const tl = guess ? VK.clamp((t - tG) / guess, 0, 1) : 1;
      timer.style.opacity = (guess ? E.smooth((t - tG + 0.15) / 0.2) * (1 - E.smooth((t - tRev) / 0.3)) : 0).toFixed(3);
      tfill.style.transform = `scaleX(${(1 - tl).toFixed(4)})`;
      tfill.style.background = tl > 0.75 ? X.danger : X.accent;
      cards.forEach((c) => {
        VK.rise(c.c, t, tO[c.i], { dist: 40, dur: 0.5, ease: "outBack", blur: 0, scale: 0.05 });
        if (!hasReveal) return;
        const r = VK.tw(t, tRev + c.i * 0.08, 0.8, "outQuint");
        const right = ans === c.i + 1;
        if (ans) {
          c.c.style.borderColor = right && t >= tRev ? X.good : "rgba(255,255,255,.14)";
          if (!right) c.c.style.opacity = ((parseFloat(c.c.style.opacity) || 0) * (1 - 0.6 * E.smooth((t - tRev) / 0.3))).toFixed(3);
          if (right) { c.c.style.scale = (1 + 0.05 * VK.pulse(t, tRev + 0.1, 0.05, 0.7)).toFixed(4); c.L.textContent = t >= tRev ? "✓" : letters[c.i]; c.L.style.background = t >= tRev ? X.good : X.accent; }
        }
        const pv = res[c.i];
        if (pv != null) {
          c.fill.style.width = (pv * r).toFixed(2) + "%";
          c.fill.style.background = right || (!ans && pv === Math.max(...res)) ? X.good : "rgba(255,255,255,.16)";
          c.fill.style.opacity = right || !ans ? ".55" : "1";
          c.pc.style.opacity = E.smooth((t - tRev) / 0.3).toFixed(3);
          c.pc.textContent = VK.num(Math.round(pv * r), 0, X.dir) + VK.digits("%", X.dir);
        } else if (right) { c.fill.style.width = (100 * r).toFixed(1) + "%"; c.fill.style.opacity = ".35"; }
      });
      const cu = VK.tw(t, hasReveal ? tRev + 0.6 : tRev, 0.5, "outBack");
      cta.style.opacity = E.smooth((t - (hasReveal ? tRev + 0.6 : tRev)) / 0.2).toFixed(3);
      cta.style.transform = `translate3d(-50%,${((1 - cu) * 40).toFixed(1)}px,0) scale(${(1 + 0.04 * Math.sin(Math.max(0, t - tRev) * 6) * (t > tRev ? 1 : 0)).toFixed(4)})`;
    });
  },
});
