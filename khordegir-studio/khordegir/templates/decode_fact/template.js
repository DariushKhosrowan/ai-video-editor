/* decode_fact — "did you know?" glitch card (viral-more). Scanlines and a seeded flicker; the eyebrow glitches in
   with an RGB split, then on `decode_at` the fact decodes from scrambled glyphs into the real sentence (a single
   text node, so Persian letters stay joined at every frame), an optional big stat decodes beside it, and the icon
   pulses. Fields: fact*, eyebrow (default "Did you know?"), stat, stat_label, icon (emoji), decode_at, source.
   Pure function of t. */
Stage.template({
  name: "decode_fact",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("decode_fact needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.fact, s.eyebrow], name: "decode_fact" });
    X.root.style.background = "radial-gradient(ellipse at 50% 45%, #0F1B2E 0%, #04070D 75%)";
    const scan = VK.div(X.root, { position: "absolute", inset: "0", backgroundImage: "repeating-linear-gradient(0deg, rgba(255,255,255,.035) 0 2px, transparent 2px 5px)", pointerEvents: "none", zIndex: "3" });
    const grid = VK.div(X.root, { position: "absolute", inset: "0", backgroundImage: "linear-gradient(rgba(56,189,248,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(56,189,248,.07) 1px,transparent 1px)", backgroundSize: "64px 64px", maskImage: "radial-gradient(ellipse at 50% 50%, #000 20%, transparent 75%)", WebkitMaskImage: "radial-gradient(ellipse at 50% 50%, #000 20%, transparent 75%)" });
    const box = VK.div(X.root, { position: "absolute", left: "160px", right: "160px", top: "0", bottom: "0", display: "flex", flexDirection: "column", justifyContent: "center", gap: "50px" });
    const top = VK.div(box, { display: "flex", alignItems: "center", gap: "30px" });
    const icon = VK.div(top, { font: `130px/1 'Noto Color Emoji', sans-serif`, filter: "drop-shadow(0 0 30px rgba(56,189,248,.6))" }); icon.textContent = s.icon || "🧠";
    const eb = VK.div(top, { font: `900 ${X.fa ? 88 : 82}px/1.1 ${X.display}`, color: X.cool, letterSpacing: X.fa ? "0" : ".04em", textTransform: X.fa ? "none" : "uppercase" });
    const ebTxt = VK.plain(s.eyebrow || X.label("Did you know?", "آیا می‌دانستی؟"));
    const row = VK.div(box, { display: "flex", alignItems: "center", gap: "60px" });
    let stat = null, statL = null;
    if (s.stat) {
      const sc = VK.div(row, { flex: "0 0 auto", textAlign: "center" });
      stat = VK.div(sc, { font: `900 260px/1 ${X.display}`, color: X.accent, direction: "ltr", textShadow: `0 0 60px ${X.accent}66`, fontVariantNumeric: "tabular-nums" });
      if (s.stat_label) { statL = VK.div(sc, { font: `700 ${X.fa ? 40 : 38}px/1.3 ${X.font}`, color: X.muted, marginTop: "8px", maxWidth: "520px" }); VK.rich(statL, s.stat_label); }
    }
    const fact = VK.div(row, { flex: "1", font: `800 ${X.fa ? 80 : 74}px/1.45 ${X.font}`, color: "#fff", minHeight: "1em" }, "t-h1");
    const factTxt = VK.plain(s.fact || "");
    fact.textContent = factTxt; VK.fit(fact, { maxH: 470, min: 36 }); fact.style.minHeight = fact.offsetHeight + "px";
    const statTxt = s.stat ? VK.digits(String(s.stat), X.dir) : "";
    const tD = Math.max(0.9, X.at(s.decode_at, 1.0));
    const dDur = VK.clamp(Array.from(factTxt).length / 45, 0.9, 2.2);
    X.cue(0.15, "glitch-zap", "eyebrow"); X.cue(tD, "typewriter-key", "decode"); X.cue(tD + dDur, "sparkle-magic", "decoded");
    X.hold(Math.max(X.clock.end + 0.4, tD + dDur + 1.8));
    const key = s._seed || "df";
    X.seek((t) => {
      const fl = VK.rng(`${key}:fl:${Math.floor(t * 12)}`)();
      X.root.style.filter = t < 0.5 && fl > 0.6 ? "brightness(1.4)" : "";
      grid.style.opacity = (0.6 + 0.4 * E.smooth(t / 0.6)).toFixed(3);
      scan.style.transform = `translate3d(0,${((t * 40) % 5).toFixed(1)}px,0)`;
      // eyebrow glitch-in (0.1–0.6 s)
      const ug = VK.clamp((t - 0.1) / 0.5, 0, 1);
      eb.textContent = ug < 1 ? VK.scramble(ebTxt, ug, t, key + "eb", 4, false) : ebTxt;
      const gl = t > 0.1 && t < 0.7 ? (1 - ug) * 10 : 0;
      eb.style.textShadow = gl > 0.2 ? `${gl.toFixed(1)}px 0 #FF2D55, ${(-gl).toFixed(1)}px 0 #00E5FF` : "0 0 30px rgba(56,189,248,.5)";
      eb.style.opacity = t < 0.1 ? "0" : "1";
      icon.style.opacity = E.smooth((t - 0.2) / 0.3).toFixed(3);
      icon.style.transform = `scale(${(1 + 0.08 * Math.sin(t * 3)).toFixed(4)})`;
      // fact decode
      const u = VK.clamp((t - tD) / dDur, 0, 1);
      if (t < tD) { fact.textContent = VK.scramble(factTxt, 0, t, key + "f", 0, true).replace(/\S/g, "▁"); fact.style.opacity = E.smooth((t - 0.4) / 0.3) * 0.35; }
      else { fact.textContent = u < 1 ? VK.scramble(factTxt, u, t, key + "f", 7, true) : factTxt; fact.style.opacity = "1"; }
      fact.style.color = u >= 1 ? "#fff" : "#9FE7FF";
      const gs = u > 0 && u < 1 ? 4 : 0;
      fact.style.textShadow = gs ? `${gs}px 0 rgba(255,45,85,.6), ${-gs}px 0 rgba(0,229,255,.6)` : "none";
      if (stat) {
        const us = VK.clamp((t - tD - 0.2) / 0.9, 0, 1);
        stat.textContent = t < tD ? "" : us < 1 ? VK.scramble(statTxt, us, t, key + "s", 3, true).replace(/[^\d۰-۹%٪.٫,٬+×]/g, (c) => "۰۱۲۳۴۵۶۷۸۹"[c.charCodeAt(0) % 10]) : statTxt;
        stat.style.transform = `scale(${(1 + 0.1 * VK.pulse(t, tD + 1.1, 0.04, 0.4)).toFixed(4)})`;
        if (statL) VK.rise(statL, t, tD + 1.1, { dist: 16 });
      }
    });
  },
});
