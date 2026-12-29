/* kinetic_words — word-by-word kinetic typography on the narration (viral-v2). Each word of `text` lands when
   it is spoken in `say` (else on an even beat): it pops from a slight scale + blur; *emphasis* words land bigger
   in the accent with a highlight box that sweeps behind them and a micro shake; a new line pushes the earlier
   ones up and dims them (stack), or replaces them (replace). The whole block drifts in slowly (camera).
   Lines: split `text` with " / " or new lines. Fields: text*, image, style (stack|replace|center), size
   (default 120), color. Pure function of t. */
Stage.template({
  name: "kinetic_words",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("kinetic_words needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text], name: "kinetic_words" });
    const style = String(s.style || "stack");
    const plate = VK.backdrop(X, s.image, { dim: 0.7, blur: 2, zoom: [1.02, 1.1], dur: 10 });
    const lines = String(s.text || "").split(/\s+\/\s+|\n/).map((l) => l.trim()).filter(Boolean).slice(0, 5);
    const size = VK.clamp(Number(s.size) || (lines.length > 3 ? 96 : 120), 60, 170);
    const cam = VK.div(X.root, { position: "absolute", inset: "0", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "10px" });
    const L = lines.map((ln) => {
      const row = VK.div(cam, { position: "relative", textAlign: "center", font: `900 ${size}px/1.18 ${X.display}`, color: s.color ? A.color(s.color) : "#fff", whiteSpace: "nowrap", textShadow: "0 12px 50px rgba(0,0,0,.55)" }, "t-hero");
      const words = VK.words(X, row, ln, { gap: "0.24em" });
      words.forEach((w) => {
        if (!w.emph) return;
        w.el.style.fontSize = "1.18em"; w.el.style.position = "relative"; w.el.style.zIndex = "1";
        const hl = VK.div(w.el, { position: "absolute", left: "-0.12em", right: "-0.12em", top: "0.12em", bottom: "0.04em", background: X.accent, borderRadius: "0.12em", zIndex: "-1", transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
        w.hl = hl;
      });
      VK.fit(row, { maxW: 1700, min: 50 });
      return { row, words };
    });
    // timing: every word on its narration time
    const flat = L.flatMap((l) => l.words);
    const tw = VK.wordTimes(X, flat, 0.3, 0.17);
    let k = 0;
    L.forEach((l) => { l.words.forEach((w) => { w.t = tw[k]; k += 1; }); l.t0 = l.words.length ? l.words[0].t : 0; });
    flat.forEach((w) => { if (w.emph) X.cue(w.t, "pop", "emphasis " + w.word); });
    const tEnd = (tw[tw.length - 1] || 0.3) + 0.6;
    X.hold(Math.max(X.clock.end + 0.4, tEnd + 1.2));
    X.seek((t) => {
      plate.update(t);
      cam.style.transform = `scale(${(1 + 0.045 * E.inOutCubic(t / Math.max(4, tEnd + 2))).toFixed(4)})`;
      let sh = { x: 0, y: 0 };
      L.forEach((l, li) => {
        const next = L[li + 1];
        const replaced = style === "replace" && next && t >= next.t0;
        const dimK = style === "stack" && next ? E.smooth((t - next.t0) / 0.35) : 0;
        l.row.style.display = style === "replace" && (t < l.t0 - 0.05 || replaced) ? "none" : "";
        l.row.style.opacity = (style === "replace" ? 1 : 1 - 0.62 * dimK).toFixed(3);
        l.row.style.transform = `scale(${(1 - 0.12 * dimK).toFixed(4)})`;
        l.words.forEach((w) => {
          const u = VK.tw(t, w.t, w.emph ? 0.42 : 0.32, w.emph ? "outBack" : "outExpo");
          VK.set(w.el, { o: E.smooth((t - w.t) / 0.08), s: (w.emph ? 1.6 : 1.25) - (w.emph ? 0.6 : 0.25) * u, y: (1 - u) * 18, blur: (1 - u) * 10 });
          if (w.hl) w.hl.style.transform = `scaleX(${VK.tw(t, w.t + 0.12, 0.35, "outQuint").toFixed(3)})`;
          if (w.hl) w.el.style.color = t >= w.t + 0.2 ? "#0B0F17" : X.accent;
          if (w.emph) { const s2 = VK.shake(t, w.t + 0.05, 0.25, 10, "kw" + w.word); sh = { x: sh.x + s2.x, y: sh.y + s2.y }; }
        });
      });
      X.root.style.translate = `${sh.x.toFixed(1)}px ${sh.y.toFixed(1)}px`;
    });
  },
});
